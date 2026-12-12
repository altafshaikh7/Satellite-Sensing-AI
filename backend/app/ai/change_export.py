"""Operator-only exact tensor export; originals and approval gates are preserved."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform

from backend.app.pipeline.files import safe_path, PipelineError
from backend.app.schemas.models import ModelMetadata, RegistrationApproval
from .change import SOURCE_SHA256, MODEL_ID, ADAPTER_ID


def export_change(source, destination):
    import torch
    from safetensors.torch import save_file, load_file
    from training.change_model import SatQuerySiameseUNet
    source=safe_path(Path(source).absolute())
    destination=safe_path(Path(destination).absolute())
    original=source.read_bytes()
    if hashlib.sha256(original).hexdigest()!=SOURCE_SHA256:
        raise PipelineError('MODEL_INTEGRITY','Source is not the pinned CD-V1 inference-only release.')
    state=torch.load(source, map_location='cpu', weights_only=True)
    expected=SatQuerySiameseUNet().state_dict()
    if state.keys()!=expected.keys() or any(v.dtype!=expected[k].dtype or v.shape!=expected[k].shape or not torch.isfinite(v).all() for k,v in state.items()):
        raise PipelineError('MODEL_FORMAT','Release tensor schema differs from the reviewed architecture.')
    destination.mkdir(parents=True,exist_ok=False)
    data=destination/'resources';data.mkdir()
    save_file({k:v.contiguous() for k,v in state.items()},str(data/'model.safetensors'))
    exported=load_file(str(data/'model.safetensors'))
    if not all(torch.equal(v,exported[k]) for k,v in state.items()):
        raise PipelineError('MODEL_INTEGRITY','Safe export changed tensor values.')
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if sha(source)!=SOURCE_SHA256:raise PipelineError('MODEL_INTEGRITY','Source changed during export.')
    audit={'source_sha256':SOURCE_SHA256,'export_sha256':sha(data/'model.safetensors'),
           'tensor_equality':True,'parameters':783425,'new_optimizer_updates':0,'public_redistribution_approved':False}
    (data/'source_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    spec={'representation':'rgb','modality':'optical','bands':['red','green','blue'],'band_indices':[1,2,3],
        'max_width':512,'max_height':512,'exact_width':512,'exact_height':512,'require_crs':True,
        'resolution_notes':'Native RGB512 only. No resize; domain generalization at different ground resolutions is unverified.',
        'color_space':'sensor_rgb','nodata_policy':'mask','scaling':{'version':'1.0.0','scale':[1/255]*3,
        'offset':[0]*3,'mean':[0]*3,'std':[1]*3,'provenance':'Reviewed CD-V1 uint8 RGB /255 training preprocessing.'}}
    files=[{'path':name,'role':role,'format':fmt,'sha256':sha(data/name),'bytes':(data/name).stat().st_size}
           for name,role,fmt in [('model.safetensors','weights','safetensors'),('source_audit.json','config','json')]]
    card=ModelMetadata.model_validate({'model_id':MODEL_ID,'version':'1.0.0','adapter_id':ADAPTER_ID,
        'artifact_kind':'trained_export','tasks':['change_detection'],'change_classes':[0,1],
        'inputs':[dict(spec,role=role) for role in ['before','after']], 'preprocessing_version':'1.0.0',
        'output_schema':'satquery.prediction.v1','files':files,
        'provenance':{'source':'User supplied CD-V1 release, pinned inference-only export',
            'license':'SECOND formal permissions unresolved; no public deployment or redistribution approval',
            'license_reference':'https://captain-whu.github.io/SCD/', 'training_run':'CD-V1 selected epoch 28, 5600 updates',
            'dataset_split_reference':'Supplied locked 968-scene internal holdout; external independence unverified',
            'split_manifest_sha256':'a59955d180dfde2e2c00e8fb8ae8451b7d933fae57b4582916d0186758d29459',
            'metrics_scope':'reported_not_locally_reproduced','metrics':{'holdout_f1':0.6228747968903311}},
        'runtime':{'device':'cpu','memory_bytes':1024**3,'dependencies':{'python':platform.python_version(),
            **{n:importlib.metadata.version(n) for n in ['torch','safetensors','numpy','Pillow','rasterio']}},
            'notes':'CPU float32 batch1, native512. Fixed worker lifecycle and existing serialized admission. No hard OS memory isolation.'}})
    (destination/'metadata.json').write_text(card.model_dump_json(indent=2),encoding='utf-8')
    approval=RegistrationApproval(reviewed_by='pending operator review',reference='Review private execution separately from unresolved public redistribution rights.')
    (destination/'approval.pending.json').write_text(approval.model_dump_json(indent=2),encoding='utf-8')
    return card


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True);p.add_argument('--destination',type=Path,required=True)
    a=p.parse_args();card=export_change(a.source,a.destination)
    print(json.dumps({'model_id':card.model_id,'tensor_equality':True,'execution_approved':False}))
