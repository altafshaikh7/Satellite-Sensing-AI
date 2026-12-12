"""Curate only hash-pinned SAR data files. Never approve or overwrite a release."""
import argparse
import importlib.metadata
import platform
import shutil
from pathlib import Path

from .sar import MODEL, REVISION, FILES, inventory, verify
from backend.app.pipeline.files import safe_path, inside
from backend.app.schemas.models import ModelMetadata, RegistrationApproval


def export(source,destination):
    source=safe_path(source.absolute())
    destination=safe_path(destination.absolute())
    entries=inventory(source)
    destination.mkdir(parents=True,exist_ok=False)
    data=destination/'resources'
    files=[]
    import hashlib
    for name in (*FILES,'file_integrity_manifest.json'):
        target=data/name.replace('.jinja','.txt')
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(inside(source,source/name),target)
        with target.open('rb') as stream:
            sha=hashlib.file_digest(stream,'sha256').hexdigest()
        if name in FILES and sha!=entries[name]['sha256']:
            raise ValueError('Unexpected release file digest')
        fmt={'.json':'json','.txt':'text','.safetensors':'safetensors'}[target.suffix]
        files.append(dict(path=target.relative_to(data).as_posix(),format=fmt,
            role='weights' if fmt=='safetensors' else 'config',bytes=target.stat().st_size,sha256=sha))
    card=ModelMetadata(model_id=MODEL,version='1.0.0',adapter_id='sar_lora_v1',artifact_kind='trained_export',
        tasks=['sar_interpretation'],preprocessing_version='1.0.0',output_schema='satquery.prediction.v1',
        files=files,inputs=[dict(role='image',representation='sar',modality='sar',bands=['VV','VH'],
            band_indices=[1,2],max_width=64,max_height=64,exact_width=64,exact_height=64,sar_representation='db',
            resolution_notes='Native EuroSAT-SAR or S1_GRD_LC patches only. No generic resolution inferred.',
            scaling=dict(version='1.0.0',scale=[1,1],offset=[0,0],mean=[0,0],std=[1,1],
                         provenance='Float32 dB then SAR training normalization in adapter'))],
        provenance=dict(source='HuggingFaceTB/SmolVLM-500M-Instruct with private SAR-V1 LoRA',
            license='Private research only. No redistribution approval.',license_reference='SAR-V1 MODEL_CARD and provenance/release_info.json',
            training_run='training_run_v2 checkpoint_00702',base_model_revision=REVISION,
            dataset_split_reference='SAR normalization training manifest',
            split_manifest_sha256='0e499124676a95fd6167744d33dd36031eae14e3cf0fd1f7cc83de0ba110d986',
            metrics_scope='reported_not_locally_reproduced'),
        runtime=dict(device='cpu',memory_bytes=3*1024**3,notes='Batch one. Optional reviewed CUDA launcher.',
            dependencies={'python':platform.python_version(),**{n:importlib.metadata.version(n) for n in
                ['torch','transformers','safetensors','peft','Pillow','numpy','rasterio']}}))
    verify(card,data)
    (destination/'metadata.json').write_text(card.model_dump_json(indent=2),encoding='utf8')
    pending=RegistrationApproval(reviewed_by='pending operator',reference='Review provenance and verify real execution before import.')
    (destination/'approval.pending.json').write_text(pending.model_dump_json(indent=2),encoding='utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--destination',type=Path,required=True)
    args=parser.parse_args()
    export(args.source,args.destination)
