"""Fixed jobs with isolated artifacts, authenticated audit records and safe retries."""
import importlib.metadata
import platform
import stat
import time
import uuid

from backend.app.schemas.pipeline import Job, JobError, OutputManifest, OutputArtifact
from .files import PipelineError, inside, digest, write_json, read_json, remove_owned
from .storage import now


WARNINGS = [
    'Internal trusted-local interface only; no public upload security certification.',
    'Memory/disk limits are polled and can overshoot; no hard OS memory isolation.',
    'Grid matching does not certify content registration or SAR calibration.',
]


def software_versions():
    values = {'python': platform.python_version()}
    for name in ('rasterio','numpy','pyproj','pydantic'):
        values[name] = importlib.metadata.version(name)
    # GDAL version comes from the installed wheel, no input is opened here.
    import rasterio
    values['gdal'] = rasterio.__gdal_version__
    return values


class JobExecutor:
    def __init__(self, storage):
        self.storage = storage

    def execute(self, job):
        from .lifecycle import Lifecycle
        manager=Lifecycle(self)
        job_id=manager.submit(job)
        try:
            return manager.run(job_id)
        except Exception:
            manager.recover()
            raise

    @property
    def lifecycle(self):
        from .lifecycle import Lifecycle
        return Lifecycle(self)

    def _execute(self, job, *, attempt_id):
        job = Job.model_validate(job).model_copy(deep=True)
        s = self.storage
        deadline = time.monotonic() + s.budgets.timeout_seconds
        job_id = attempt_id
        folder = inside(s.root, s.root/'jobs'/job_id)
        folder.mkdir()
        work = inside(s.root, folder/'work')
        work.mkdir()
        record = OutputManifest(job_id=job_id, status='IN_PROGRESS', success=False, parameters=job,
            budgets=s.budgets, input_hashes=[], input_crs=[], software=software_versions(),
            started_at=now(), warnings=list(WARNINGS))
        manifest_file = folder/'manifest.json'
        try:
            write_json(manifest_file, record, s.budgets.max_manifest_bytes, s.key)
        except Exception:
            remove_owned(s.root, folder)
            raise
        try:
            loaded = [s.load(i, verify=False) for i in job.image_ids]
            manifests, paths = zip(*loaded)
            record.input_hashes = [m.sha256 for m in manifests]
            record.input_crs = [m.file_metadata.crs for m in manifests]
            for image_id in job.image_ids:
                s.load(image_id, deadline=deadline)
            if sum(m.file_bytes for m in manifests) > s.budgets.max_input_bytes:
                raise PipelineError('SIZE_LIMIT', 'Aggregate job inputs exceed byte budget.')
            inference_payload={}
            if job.operation=='infer':
                from backend.app.ai.registry import ModelRegistry
                inference_payload={'model_bundle':ModelRegistry(s).bundle(job.inference),
                    'inference_inputs':[m.model_dump(mode='json',exclude_computed_fields=True) for m in manifests]}
            result = s.runner.run({'kind': 'job', 'job': job.model_dump(mode='json'),
                'paths': [str(p) for p in paths], 'hashes': record.input_hashes,
                'declarations': [m.user_declaration.model_dump(mode='json') if m.user_declaration else None for m in manifests],
                'benchmarks': s.benchmarks, 'budgets': s.budgets.model_dump(mode='json'), 'output': str(work),**inference_payload}, work, deadline)
            for image_id in job.image_ids:
                s.load(image_id, deadline=deadline)  # Integrity after native code returns.
            artifacts = []
            for output in result['artifacts']:
                allowed=('change-mask.tif','change-mask.png','change-overlay.png') if job.operation=='infer' and job.inference.model_id=='satquery-cd-v1' else ('raster.tif','first.tif','second.tif')
                if output['name'] not in allowed or (not output['name'].endswith('.png') and output.get('metadata') is None):
                    raise PipelineError('OUTPUT_VALIDATION', 'Unexpected worker artifact name.')
                path = inside(s.root, work/output['name'])
                if digest(path, s.budgets.max_output_bytes, deadline) != (output['sha256'], output['file_bytes']):
                    raise PipelineError('OUTPUT_INTEGRITY', 'Output changed after validation.')
                artifacts.append(OutputArtifact(relative_path=path.relative_to(s.root).as_posix(),
                    sha256=output['sha256'], file_bytes=output['file_bytes'], metadata=output['metadata']))
                path.chmod(stat.S_IREAD)
            (work/'request.json').unlink()
            (work/'result.json').unlink()
            if job.operation=='infer':
                from backend.app.ai.registry import inspect_artifacts
                from backend.app.ai.preprocessing import prepare_inputs
                from backend.app.ai.results import validate_prediction
                from backend.app.schemas.models import ModelMetadata,RegistrationApproval,ValidatedPrediction
                bundle=ModelRegistry(s).bundle(job.inference)
                if bundle is None or not result.get('prediction'):raise PipelineError('MODEL_OUTPUT_INVALID','No validated model result was returned.')
                card=ModelMetadata.model_validate(bundle['metadata']);approval=RegistrationApproval.model_validate(bundle['approval'])
                from pathlib import Path
                inspect_artifacts(card,Path(bundle['directory']),deadline=deadline)
                predicted=ValidatedPrediction.model_validate(result['prediction'])
                prepared=prepare_inputs(card,manifests);verified_masks=None
                if card.adapter_id=='siamese_unet_cd_v1':
                    from backend.app.ai.change import verify_change_artifacts
                    if {o['name'] for o in result['artifacts']}!={'change-mask.tif','change-mask.png','change-overlay.png'} or len(result['artifacts'])!=3 or predicted.prediction.change is None:
                        raise PipelineError('OUTPUT_VALIDATION','Incomplete CD-V1 artifact inventory.')
                    verified_masks,statistics=verify_change_artifacts(work,predicted.prediction.change.mask_artifact_id,prepared[0],s.budgets.max_output_bytes)
                    if statistics!=result['report'].get('statistics'):raise PipelineError('OUTPUT_INTEGRITY','Reported statistics differ from actual mask.')
                record.prediction=validate_prediction(predicted.prediction,job.inference,card,approval,prepared,predicted.provenance,verified_masks=verified_masks)
            record.outputs = artifacts
            record.validation = result['report']
            record.status, record.success = 'VERIFIED', True
        except BaseException as exc:
            record.status, record.success = 'BLOCKED', False
            record.error = JobError(code=getattr(exc, 'code', type(exc).__name__), message=str(exc)[:4096])
            record.outputs = []
            record.prediction = None
            remove_owned(s.root, work)
        finally:
            record.completed_at = now()
        try:
            write_json(manifest_file, record, s.budgets.max_manifest_bytes, s.key)
        except Exception as exc:
            # A result without a committed audit record is not a successful job.
            remove_owned(s.root, work)
            record.outputs, record.validation = [], {}
            record.prediction = None
            record.status, record.success = 'BLOCKED', False
            record.error = JobError(code=getattr(exc, 'code', type(exc).__name__), message='Result manifest commit failed.')
            try:
                write_json(manifest_file, record, s.budgets.max_manifest_bytes, s.key)
            except Exception:
                remove_owned(s.root, folder)
                raise
        return record

    def verify(self, job_id):
        # Legacy signed artifacts remain readable without rewriting their schema.
        # New attempts require a committed durable outcome before publication.
        state=self.storage.state
        with state.transaction() as db:
            state.validate_catalog(db)
            exists=db.execute('SELECT 1 FROM records WHERE name=?',('attempt:'+job_id,)).fetchone()
            if exists:
                reference=state.get(db,'attempt:'+job_id)
                record=state.job(db,reference['job_id'])
                if record.lifecycle not in ('completed','failed','cancelled') or not record.outcome or record.outcome['attempt_id']!=job_id:
                    raise PipelineError('NOT_PUBLISHED','Attempt is not a finalized durable result.')
                return self.lifecycle._result(record)
        result=self._verify(job_id)
        if result.completed_at is None:
            raise PipelineError('NOT_PUBLISHED','Legacy incomplete artifacts are not finalized results.')
        return result

    def _verify(self, job_id):
        import re
        if not re.fullmatch('[0-9a-f]{32}', job_id):
            raise PipelineError('UNSAFE_ID', 'Malformed job ID.')
        s = self.storage
        folder = inside(s.root, s.root/'jobs'/job_id)
        record = OutputManifest.model_validate(read_json(folder/'manifest.json', s.budgets.max_manifest_bytes, s.key))
        if record.job_id != job_id:
            raise PipelineError('MANIFEST_INTEGRITY', 'Job identity mismatch.')
        for artifact in record.outputs:
            path = inside(s.root, s.root/artifact.relative_path)
            if path.parent != folder/'work' or digest(path, s.budgets.max_output_bytes) != (artifact.sha256, artifact.file_bytes):
                raise PipelineError('OUTPUT_INTEGRITY', 'Output hash, size or location mismatch.')
        return record
