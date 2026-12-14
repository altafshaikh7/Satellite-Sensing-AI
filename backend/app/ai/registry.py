"""Authenticated capability metadata and data-only local artifact inspection."""
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import os
import struct
import time

from backend.app.schemas.models import ModelMetadata, RegistrationApproval
from backend.app.pipeline.files import PipelineError, canonical, inside, digest, safe_path


def unique_object(pairs):
    value={}
    for key,item in pairs:
        if key in value:raise ValueError('Duplicate JSON keys are not accepted.')
        value[key]=item
    return value


def inspect_artifacts(card, directory, *, deadline=None):
    try:
        return _inspect_artifacts(card,directory,deadline=deadline)
    except PipelineError:
        raise
    except (OSError,ValueError,TypeError,KeyError) as exc:
        raise PipelineError('MODEL_FORMAT','Artifact data failed bounded structural validation.') from exc


def _inspect_artifacts(card, directory, *, deadline=None):
    """Hash/structure checks, not model deserialization or scientific validation."""
    for item in card.files:
        path=inside(directory,directory/item.path)
        if not path.is_file():raise PipelineError('MODEL_UNAVAILABLE','A declared model artifact is missing.')
        if digest(path,item.bytes,deadline)!=(item.sha256,item.bytes):
            raise PipelineError('MODEL_INTEGRITY','Model artifact hash or size mismatch.')
        if item.format=='json':
            if item.bytes>8*1024**2:raise PipelineError('MODEL_FORMAT','Configuration JSON exceeds bounded parser budget.')
            with path.open('r',encoding='utf-8') as stream:
                value=json.load(stream,object_pairs_hook=unique_object)
            if not isinstance(value,(dict,list)):raise PipelineError('MODEL_FORMAT','Configuration must be JSON data.')
        elif item.format=='text':
            if item.bytes>16*1024**2:raise PipelineError('MODEL_FORMAT','Text resource exceeds parser budget.')
            with path.open('r',encoding='utf-8') as stream:stream.read()
        else:
            with path.open('rb') as stream:
                prefix=stream.read(8)
                if len(prefix)!=8:raise PipelineError('MODEL_FORMAT','Truncated safetensors prefix.')
                length=struct.unpack('<Q',prefix)[0]
                if not 2<=length<=min(8*1024**2,item.bytes-8):raise PipelineError('MODEL_FORMAT','Unsafe safetensors header length.')
                header=json.loads(stream.read(length),object_pairs_hook=unique_object)
            if not isinstance(header,dict):raise PipelineError('MODEL_FORMAT','Safetensors header must be a mapping.')
            widths={'F64':8,'F32':4,'F16':2,'BF16':2,'I64':8,'I32':4,'I16':2,'I8':1,'U8':1,'BOOL':1}
            intervals=[]
            for name,tensor in header.items():
                if name=='__metadata__':
                    if not isinstance(tensor,dict) or any(not isinstance(v,str) for v in tensor.values()):raise PipelineError('MODEL_FORMAT','Invalid tensor metadata.')
                    continue
                if not isinstance(tensor,dict) or tensor.get('dtype') not in widths:raise PipelineError('MODEL_FORMAT','Unsupported tensor dtype/header.')
                shape=tensor.get('shape');offsets=tensor.get('data_offsets')
                if not isinstance(shape,list) or len(shape)>16 or any(type(v)!=int or not 0<=v<=2**31 for v in shape):raise PipelineError('MODEL_FORMAT','Invalid tensor shape.')
                if not isinstance(offsets,list) or len(offsets)!=2 or any(type(v)!=int for v in offsets):raise PipelineError('MODEL_FORMAT','Invalid tensor offsets.')
                start,end=offsets
                if not 0<=start<=end<=item.bytes-8-length or end-start!=math.prod(shape)*widths[tensor['dtype']]:raise PipelineError('MODEL_FORMAT','Tensor byte extent mismatch.')
                intervals.append((start,end))
            cursor=0
            for start,end in sorted(intervals):
                if start!=cursor:raise PipelineError('MODEL_FORMAT','Tensor data has overlap or gaps.')
                cursor=end
            if not intervals or cursor!=item.bytes-8-length:raise PipelineError('MODEL_FORMAT','No tensors or unaccounted tensor bytes.')


def availability(card, approval, *, catalog):
    reasons=[]
    if card.artifact_kind!='trained_export':reasons.append('Software test artifacts are not production models.')
    if not approval.trained_export_verified or not approval.execution_approved or not card.provenance.training_run:
        reasons.append('No operator-verified trained export approved for execution.')
    if card.adapter_id not in catalog:reasons.append('No reviewed adapter implementation is installed.')
    if card.adapter_id=='smolvlm_merged_cpu_v1' and not {'torch','transformers','safetensors','Pillow'}<=set(card.runtime.dependencies):
        reasons.append('Optical adapter requires exact torch/transformers/safetensors/Pillow versions.')
    if card.adapter_id=='smolvlm_lora_cpu_v1' and not {'torch','transformers','peft','safetensors','Pillow'}<=set(card.runtime.dependencies):
        reasons.append('LoRA adapter requires exact torch/transformers/peft/safetensors/Pillow versions.')
    if card.adapter_id=='smolvlm_lora_cpu_v1':
        from .lora import validate_card
        try:validate_card(card)
        except PipelineError as exc:reasons.append(exc.code+': '+str(exc))
    if card.adapter_id=='fusion_v1':
        from .fusion_release import inventory, MODEL, ADAPTER, MANIFEST, WEIGHTS, INDEX
        if (card.model_id!=MODEL or card.tasks!=['optical_sar'] or card.version!='1.0.0'
                or {f.path:f.sha256 for f in card.files}!={WEIGHTS:ADAPTER,INDEX:MANIFEST}):
            reasons.append('Unexpected Fusion V1 identity.')
        try:inventory()
        except (OSError,ValueError):reasons.append('Private Fusion V1 release unavailable.')
    if card.adapter_id=='sar_lora_v1':
        from .sar import MODEL, REVISION, MANIFEST
        if (card.model_id!=MODEL or card.tasks!=['sar_interpretation'] or card.provenance.base_model_revision!=REVISION
                or not any(f.path=='file_integrity_manifest.json' and f.sha256==MANIFEST for f in card.files)
                or not {'torch','transformers','peft','safetensors','Pillow','numpy','rasterio'}<=set(card.runtime.dependencies)):
            reasons.append('Expected the reviewed SAR-V1 release and exact dependency versions.')
    if card.adapter_id=='siamese_unet_cd_v1':
        from .change import validate_card
        try:validate_card(card)
        except PipelineError as exc:reasons.append(exc.code+': '+str(exc))
        if not {'torch','safetensors','numpy','Pillow','rasterio'}<=set(card.runtime.dependencies):
            reasons.append('CD-V1 requires exact reviewed runtime dependency versions.')
    if card.runtime.requires_hard_isolation:reasons.append('Required hard OS isolation is unavailable.')
    if card.runtime.device!='cpu':reasons.append('CUDA execution readiness has not been verified.')
    for name,version in card.runtime.dependencies.items():
        try:actual=platform.python_version() if name=='python' else importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:actual=None
        if (name=='torch' and version=='2.9.1+cpu' and actual=='2.9.1+cu126'
                and os.environ.get('SATQUERY_DEVICE')=='cuda' and card.adapter_id in ('smolvlm_lora_cpu_v1','siamese_unet_cd_v1','sar_lora_v1')):
            continue
        if actual!=version:reasons.append(f'Required dependency version unavailable: {name}.')
    return reasons


class ModelRegistry:
    def __init__(self, storage):
        self.storage=storage

    @staticmethod
    def key(model_id,version):
        # Validate identity independently of filesystem string construction.
        from pydantic import TypeAdapter
        from backend.app.schemas.models import Identifier,Version
        TypeAdapter(Identifier).validate_python(model_id);TypeAdapter(Version).validate_python(version)
        return 'model:'+model_id+'@'+version

    def directory(self,model_id,version):
        token=hashlib.sha256(self.key(model_id,version).encode()).hexdigest()
        return inside(self.storage.root,self.storage.root/'models'/token)

    def register(self,metadata,approval):
        card=ModelMetadata.model_validate(metadata)
        approval=RegistrationApproval.model_validate(approval)
        if not approval.license_reviewed:raise PipelineError('UNTRUSTED_MODEL','Operator license/source review is required; declarations alone cannot authorize loading.')
        key=self.key(card.model_id,card.version)
        record={'metadata':card.model_dump(mode='json'),'approval':approval.model_dump(mode='json'),
                'digest':hashlib.sha256(canonical(card)).hexdigest(),'registered_at':time.time()}
        with self.storage.state.transaction() as db:
            if db.execute('SELECT 1 FROM records WHERE name=?',(key,)).fetchone():raise PipelineError('MODEL_VERSION_CONFLICT','Model versions are immutable; register a new version.')
            if self.storage.state.accounting(db)['admitted_bytes']>self.storage.operations.aggregate_bytes:raise PipelineError('AGGREGATE_QUOTA','Existing model/storage bytes exceed quota.')
            self.storage.state.put(db,key,record)
            self.storage.state.event(db,'model_registered',card.model_id,version=card.version,digest=record['digest'])
        return self.status(card.model_id,card.version)

    def record(self,model_id,version):
        key=self.key(model_id,version)
        with self.storage.state.transaction(read_only=True) as db:
            if not db.execute('SELECT 1 FROM records WHERE name=?',(key,)).fetchone():raise PipelineError('MODEL_UNAVAILABLE','Requested model version is not registered.')
            record=self.storage.state.get(db,key)
        card=ModelMetadata.model_validate(record['metadata'])
        if card.model_id!=model_id or card.version!=version or hashlib.sha256(canonical(card)).hexdigest()!=record['digest']:
            raise PipelineError('MODEL_INTEGRITY','Model identity or contract digest is inconsistent.')
        RegistrationApproval.model_validate(record['approval'])
        return record

    def status(self,model_id,version):
        from .runtime import adapter_catalog
        try:record=self.record(model_id,version)
        except PipelineError as exc:
            if exc.code!='MODEL_UNAVAILABLE':raise
            return {'registered':False,'metadata_validated':False,'artifacts':'unavailable','available':False,'reasons':[str(exc)]}
        card=ModelMetadata.model_validate(record['metadata']);approval=RegistrationApproval.model_validate(record['approval'])
        reasons=availability(card,approval,catalog=adapter_catalog(approval))
        artifact_state='validated'
        try:inspect_artifacts(card,self.directory(model_id,version),deadline=time.monotonic()+self.storage.budgets.timeout_seconds)
        except (ValueError,OSError,KeyError,TypeError) as exc:
            artifact_state='unavailable' if getattr(exc,'code',None)=='MODEL_UNAVAILABLE' else 'invalid'
            reasons.append(getattr(exc,'code','MODEL_FORMAT'))
        return {'registered':True,'metadata_validated':True,'artifacts':artifact_state,
                'available':artifact_state=='validated' and not reasons,'reasons':reasons,'contract_digest':record['digest']}

    def pin(self,request):
        try:record=self.record(request.model_id,request.model_version)
        except PipelineError as exc:
            if exc.code=='MODEL_UNAVAILABLE':return request
            raise
        if request.expected_model_digest is not None and request.expected_model_digest!=record['digest']:
            raise PipelineError('MODEL_VERSION_MISMATCH','Requested contract digest does not match this version.')
        return request.model_copy(update={'expected_model_digest':record['digest']})

    def bundle(self,request):
        if request.expected_model_digest is None:return None
        record=self.record(request.model_id,request.model_version)
        if request.expected_model_digest!=record['digest']:raise PipelineError('MODEL_VERSION_MISMATCH','Pinned model contract changed.')
        return {**record,'directory':str(self.directory(request.model_id,request.model_version))}

    def candidates(self,task,manifests,*,compatible_only=False):
        from .preprocessing import prepare_inputs
        with self.storage.state.transaction(read_only=True) as db:records=self.storage.state.records(db,'model:')
        result=[]
        for _,record in records:
            card=ModelMetadata.model_validate(record['metadata'])
            reasons=[]
            if task not in card.tasks:reasons.append('UNSUPPORTED_TASK')
            else:
                try:prepare_inputs(card,manifests)
                except PipelineError as exc:reasons.append(exc.code)
            # Resolution never needs artifact I/O for unrelated or incompatible specialists.
            if compatible_only and reasons:
                continue
            result.append({'model_id':card.model_id,'version':card.version,'compatible':not reasons,
                           'compatibility_errors':reasons,'status':self.status(card.model_id,card.version)})
        return result

    def resolve(self,task,manifests):
        """Sorted available matches; caller must explicitly choose and pin a version."""
        matches=[item for item in self.candidates(task,manifests,compatible_only=True) if item['compatible'] and item['status']['available']]
        if not matches:raise PipelineError('MODEL_UNAVAILABLE','No available model matches the requested task and input contracts.')
        return sorted(matches,key=lambda item:(item['model_id'],item['version']))
