"""Fixed reviewed adapter boundary, gated by trusted local runtime approval."""
from datetime import datetime,timezone
import hashlib
from pathlib import Path
import platform
import os
import time
from types import MappingProxyType
from typing import Protocol

from backend.app.schemas.models import ModelMetadata,RegistrationApproval,RawPrediction,InferenceProvenance
from backend.app.schemas.pipeline import InputManifest,Budgets
from backend.app.pipeline.files import PipelineError,canonical,inside,digest
from backend.app.geospatial.validation import inspect_raster,BenchmarkRegistry
from .preprocessing import prepare_inputs,read_prepared
from .registry import inspect_artifacts,availability
from .results import validate_prediction


class ModelAdapter(Protocol):
    """Implement in reviewed application source, never load code named by a card."""
    def load(self, metadata: ModelMetadata, directory: Path) -> None: ...
    def infer(self, request, inputs) -> RawPrediction: ...
    def close(self) -> None: ...


# Future additions require reviewed source and artifact/load/evaluation evidence.
# Test doubles live exclusively in tests; metadata cannot add entries here.
ADAPTERS = MappingProxyType({})


def adapter_catalog(approval):
    """Candidate code is enabled only by trusted recorded runtime verification."""
    if not approval.adapter_runtime_verified:return ADAPTERS
    from .smolvlm import SmolVLMAdapter
    from .lora import SmolVLMLoraAdapter
    from .change import CDV1Adapter
    from .sar import SARAdapter
    from .fusion import FusionAdapter
    return MappingProxyType({**ADAPTERS,'fusion_v1':FusionAdapter,'smolvlm_merged_cpu_v1':SmolVLMAdapter,'smolvlm_lora_cpu_v1':SmolVLMLoraAdapter,'siamese_unet_cd_v1':CDV1Adapter,'sar_lora_v1':SARAdapter})


def check_request(request,card,digest_value):
    if (request.model_id,request.model_version,request.expected_model_digest)!=(card.model_id,card.version,digest_value):
        raise PipelineError('MODEL_VERSION_MISMATCH','Explicit model identity/digest does not match the registered contract.')
    if request.task not in card.tasks:raise PipelineError('UNSUPPORTED_TASK','Model does not declare this task.')
    if request.preprocessing_version!=card.preprocessing_version:raise PipelineError('PREPROCESSING_VERSION','Requested preprocessing version differs from the model contract.')


def invoke_adapter(adapter,request,card,approval,arrays,prepared,model_digest, directory, *, output=None, max_bytes=None):
    """Internal reviewed-code seam; not deserializable or exposed by job requests."""
    started=datetime.now(timezone.utc)
    try:
        device=os.environ.get('SATQUERY_DEVICE','cpu')
        if device not in ('cpu','cuda'):
            raise PipelineError('MODEL_DEVICE','Invalid operator device.')
        local_cuda=device=='cuda' and getattr(card,'adapter_id',None)!='fusion_v1'
        if local_cuda:
            import torch
            if not torch.cuda.is_available() or card is None or card.adapter_id not in ('smolvlm_lora_cpu_v1','siamese_unet_cd_v1','sar_lora_v1'):
                raise PipelineError('MODEL_DEVICE','CUDA unavailable for this adapter. Relaunch in CPU mode.')
            torch.cuda.reset_peak_memory_stats()
        loaded=time.perf_counter()
        adapter.load(card,directory)
        if local_cuda:
            adapter.model.to(device)
            adapter.environment['device']=device
            torch.cuda.synchronize()
        if hasattr(adapter,'environment'):
            adapter.environment['runtime_load_seconds']=str(time.perf_counter()-loaded)
        raw=adapter.infer(request,arrays)
        if local_cuda:
            torch.cuda.synchronize()
            adapter.environment['peak_cuda_allocated_bytes']=str(torch.cuda.max_memory_allocated())
        artifacts=[];masks=None;report=None
        if card.adapter_id=='siamese_unet_cd_v1':
            if output is None:raise PipelineError('OUTPUT_VALIDATION','CD-V1 requires a managed artifact directory.')
            artifacts,masks,report=adapter.write_artifacts(output,arrays,max_bytes)
    except RuntimeError as exc:
        if 'out of memory' in str(exc).lower():
            raise PipelineError('MODEL_MEMORY','Device memory exhausted. Retry in CPU mode.') from exc
        raise
    finally:
        adapter.close()
    provenance=InferenceProvenance(model_id=card.model_id,model_version=card.version,model_digest=model_digest,
        model_artifact_hashes={f.path:f.sha256 for f in card.files},preprocessing_version=card.preprocessing_version,
        preprocessing=prepared,input_hashes={p['image_id']:p['sha256'] for p in prepared},
        started_at=started,completed_at=datetime.now(timezone.utc),adapter_id=card.adapter_id,
        execution_environment={'python':platform.python_version(),'device':card.runtime.device,
                               **getattr(adapter,'environment',{})})
    prediction=validate_prediction(raw,request,card,approval,prepared,provenance,verified_masks=masks)
    return (prediction,artifacts,report) if output is not None else prediction


def execute_inference(job,payload):
    request=job.inference
    bundle=payload.get('model_bundle')
    if bundle is None:raise PipelineError('MODEL_UNAVAILABLE','No registered model contract was pinned when this job was submitted.')
    card=ModelMetadata.model_validate(bundle['metadata']);approval=RegistrationApproval.model_validate(bundle['approval'])
    model_digest=hashlib.sha256(canonical(card)).hexdigest()
    check_request(request,card,model_digest)
    if bundle['digest']!=model_digest:raise PipelineError('MODEL_INTEGRITY','Model bundle digest mismatch.')
    root=Path(payload['coordination']['root'])
    token=hashlib.sha256(('model:'+card.model_id+'@'+card.version).encode()).hexdigest()
    directory=inside(root,root/'models'/token)
    if Path(bundle['directory'])!=directory:raise PipelineError('UNSAFE_PATH','Model directory is not the registered managed location.')
    budgets=Budgets.model_validate(payload['budgets'])
    if os.environ.get('SATQUERY_DEVICE')=='cuda' and budgets.concurrency!=1:
        raise PipelineError('MODEL_RESOURCE_LIMIT','CUDA requires one worker slot.')
    deadline=payload['coordination']['deadline']
    inspect_artifacts(card,directory,deadline=deadline)
    if card.runtime.requires_hard_isolation:raise PipelineError('ISOLATION_REQUIRED','Model requires unavailable hard OS isolation.')
    if card.runtime.memory_bytes>budgets.memory_bytes:raise PipelineError('MODEL_RESOURCE_LIMIT','Model minimum memory exceeds this worker budget.')
    manifests=[InputManifest.model_validate(m) for m in payload['inference_inputs']]
    if [m.image_id for m in manifests]!=job.image_ids:raise PipelineError('INPUT_INTEGRITY','Inference input references changed.')
    registry=BenchmarkRegistry(payload.get('benchmarks',{}))
    for manifest,path in zip(manifests,payload['paths'],strict=True):
        expected=inside(root,root/manifest.relative_path)
        if Path(path)!=expected or digest(expected,budgets.max_input_bytes,deadline)!=(manifest.sha256,manifest.file_bytes):
            raise PipelineError('INPUT_INTEGRITY','Inference input hash/path mismatch.')
        observed=inspect_raster(path,limits=budgets.raster,registry=registry)
        if not observed.valid or observed.metadata!=manifest.file_metadata:
            raise PipelineError('INPUT_INTEGRITY','Observed raster metadata differs from the verified input manifest.')
    prepared=prepare_inputs(card,manifests)
    catalog=adapter_catalog(approval)
    reasons=availability(card,approval,catalog=catalog)
    if reasons:raise PipelineError('MODEL_UNAVAILABLE',' '.join(reasons))
    if card.adapter_id=='fusion_v1':
        from .fusion import pixels,confirm,FusionAdapter
        confirm(request,prepared)
        arrays=[(pixels(path,r,budgets.raster,registry),r) for path,r in zip(payload['paths'],prepared,strict=True)]
        adapter=FusionAdapter(inside(root,Path(payload['output'])))
    else:
        adapter=catalog[card.adapter_id]()
        arrays=[read_prepared(path,recipe,limits=budgets.raster,registry=registry) for path,recipe in zip(payload['paths'],prepared,strict=True)]
    prediction,artifacts,report=invoke_adapter(adapter,request,card,approval,arrays,prepared,model_digest,directory,
        output=inside(root,Path(payload['output'])),max_bytes=budgets.max_output_bytes)
    inspect_artifacts(card,directory,deadline=deadline)
    for manifest,path in zip(manifests,payload['paths'],strict=True):
        if digest(Path(path),budgets.max_input_bytes,deadline)!=(manifest.sha256,manifest.file_bytes):raise PipelineError('INPUT_INTEGRITY','Input changed during inference.')
    return {'artifacts':artifacts,'prediction':prediction.model_dump(mode='json'),
            'report':{'operation':'infer','model_digest':model_digest,'preprocessing_version':card.preprocessing_version,
                      'structure_validated':True,'semantic_accuracy_verified':False,**(report or {})}}
