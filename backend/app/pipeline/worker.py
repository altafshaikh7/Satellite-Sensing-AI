"""Private, fixed-operation subprocess. Request files are application-owned."""
from pathlib import Path
import sys
import os
import threading
import time

from .files import PipelineError, read_json, write_json, digest, canonical


def execute(request):
    # Heavy/native imports only happen in the killable worker.
    from backend.app.schemas.pipeline import Budgets, Job
    from backend.app.schemas.raster import Declaration
    from backend.app.geospatial.validation import inspect_raster, BenchmarkRegistry
    from backend.app.geospatial.reprojection import reproject_raster
    from backend.app.geospatial.alignment import align_pair
    budgets = Budgets.model_validate(request['budgets'])
    limits = budgets.raster.model_copy(update={'max_file_bytes': min(budgets.max_input_bytes, budgets.raster.max_file_bytes)})
    paths = [Path(p) for p in request['paths']]
    for path, expected in zip(paths, request['hashes'], strict=True):
        if digest(path, budgets.max_input_bytes)[0] != expected:
            raise PipelineError('INPUT_INTEGRITY', 'Input changed before native processing.')
    registry = BenchmarkRegistry(request.get('benchmarks', {}))
    declarations = [Declaration.model_validate(d) if d else None for d in request['declarations']]
    def inspect(path, declaration=None):
        result = inspect_raster(path, declaration=declaration, limits=limits, registry=registry)
        if not result.valid:
            errors=[i for i in result.issues if i.severity=='error']
            raise PipelineError(str(errors[0].code) if errors else 'INVALID_RASTER',
                                '; '.join(i.message for i in result.issues))
        return result
    if request['kind'] == 'stage':
        result = inspect(paths[0])
        declared = inspect(paths[0], declarations[0])
        return {'inspection': result.model_dump(mode='json', exclude_computed_fields=True),
                'declared': declared.metadata.model_dump(mode='json')}
    if request['kind'] != 'job':
        raise PipelineError('INVALID_OPERATION', 'Unknown internal operation.')
    job = Job.model_validate(request['job'])
    if job.operation=='infer':
        from backend.app.ai.runtime import execute_inference
        return execute_inference(job,request)
    if job.operation=='preview':
        from backend.app.geospatial.preview import preview
        return {'artifacts':[], 'report':preview(paths[0],limits,registry)}
    if job.operation=='statistics':
        from backend.app.geospatial.statistics import band_statistics
        return {'artifacts':[], 'report':band_statistics(paths[0],limits,registry)}
    folder = Path(request['output'])
    warp_limits = budgets.warp.model_copy(update={
        'max_output_bytes': min(budgets.max_output_bytes, budgets.warp.max_output_bytes),
        'max_tile_bytes': min(budgets.warp.max_tile_bytes, budgets.memory_bytes//8),
        'warp_memory_mb': min(budgets.warp.warp_memory_mb, max(1,budgets.memory_bytes//(16*1024**2)))})
    outputs = []
    from backend.app.geospatial.indices import BANDS, spectral
    if job.operation in BANDS:
        outputs = [folder/'raster.tif']
        report = spectral(paths,limits,registry,job.operation,outputs[0],job.threshold,budgets.max_output_bytes)
    elif job.operation == 'inspect':
        report = inspect(paths[0], declarations[0])
    elif job.operation == 'reproject':
        outputs = [folder/'raster.tif']
        report = reproject_raster(paths[0], outputs[0], job.grid, resampling=job.resampling,
            categorical=job.categorical, limits=warp_limits, source_limits=limits, declaration=declarations[0])
    else:
        outputs = [folder/'first.tif', folder/'second.tif']
        report = align_pair(paths, outputs, workflow=job.workflow, reference_index=job.reference_index,
            resampling=(job.resampling,)*2, categorical=(job.categorical,)*2, limits=warp_limits,
            source_limits=limits, declarations=declarations)
    artifacts = []
    for path in outputs:
        # Outputs may legitimately exceed input policy; retain dimension/block limits.
        validation = inspect_raster(path, limits=limits.model_copy(update={'max_file_bytes': budgets.max_output_bytes}))
        if not validation.valid:
            raise PipelineError('OUTPUT_VALIDATION', 'Output raster validation failed.')
        sha, size = digest(path, budgets.max_output_bytes)
        artifacts.append({'name': path.name, 'sha256': sha, 'file_bytes': size,
                          'metadata': validation.metadata.model_dump(mode='json')})
    for path, expected in zip(paths, request['hashes'], strict=True):
        if digest(path, budgets.max_input_bytes)[0] != expected:
            raise PipelineError('INPUT_INTEGRITY', 'Input changed during processing.')
    return {'artifacts': artifacts, 'report': report if isinstance(report,dict) else report.model_dump(mode='json', exclude_computed_fields=True)}


def main():
    request_file = Path(sys.argv[1])
    request = read_json(request_file, 8*1024**2)
    try:
        if 'coordination' not in request:
            raise PipelineError('COORDINATION_REQUIRED','Worker requires an application-controlled lease.')
        lease=request['coordination']
        from .locks import FileLock, worker_slot
        root=Path(lease['root'])
        identity=lease['identity']
        from .files import inside
        inside(root,request_file)
        if request_file.parent not in (root/'temporary'/identity,root/'jobs'/identity/'work'):
            raise PipelineError('UNSAFE_PATH','Worker request path does not match lease.')
        # Independent deadline watchdog survives parent termination. It is not
        # hard isolation: native code holding the GIL can delay a Python thread.
        def watchdog():
            remaining=max(0,lease['deadline']-time.monotonic())
            time.sleep(remaining)
            os._exit(124)
        threading.Thread(target=watchdog,daemon=True).start()
        with FileLock(root,'worker-'+identity).held(max(0,lease['deadline']-time.monotonic())):
            with worker_slot(root,lease['slots'],lease['deadline']):
                # Recovery might have won the lock before this delayed child.
                # A removed request can never execute after recovery or retry.
                if read_json(request_file,8*1024**2)!=request:
                    raise PipelineError('STATE_CONFLICT','Worker request changed before admission.')
                result = {'success': True, 'result': execute(request)}
                write_json(request_file.parent/'result.json',result,request['budgets']['max_manifest_bytes'])
                return
    except Exception as exc:
        code = getattr(exc, 'code', None) or getattr(getattr(exc, 'issue', None), 'code', None) or type(exc).__name__
        result = {'success': False, 'error': {'code': str(code), 'message': str(exc)[:4096]}}
    write_json(request_file.parent/'result.json', result, request['budgets']['max_manifest_bytes'])


if __name__ == '__main__':
    main()
