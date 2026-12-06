"""Curate preserved local LoRAs into the existing data-only model import contract."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import shutil

from backend.app.pipeline.files import PipelineError, safe_path
from backend.app.schemas.models import ModelMetadata, RegistrationApproval
from .lora import IDENTITIES, BASE_ID, BASE_REVISION, BASE_SHA256, audit_checkpoint, sha256
from .registry import inspect_artifacts


def export_lora(vault, base, destination, model_id):
    """Never modifies originals or grants operator execution approval."""
    source = safe_path(Path(vault).absolute()/IDENTITIES[model_id][3])
    audit = audit_checkpoint(source, model_id)
    base = safe_path(Path(base).absolute())
    if sha256(base/'model.safetensors') != BASE_SHA256:
        raise PipelineError('MODEL_INTEGRITY', 'Pinned base weights do not match the reviewed repository digest.')
    destination = safe_path(Path(destination).absolute())
    destination.mkdir(parents=True, exist_ok=False)
    data = destination/'resources'
    (data/'base').mkdir(parents=True)
    (data/'adapter').mkdir()
    for name in ['model.safetensors','config.json','generation_config.json']:
        shutil.copyfile(base/name, data/'base'/name)
    for name in ['adapter_model.safetensors','adapter_config.json','processor_config.json','tokenizer_config.json','tokenizer.json']:
        shutil.copyfile(source/name, data/'adapter'/name)
    # Preserve template bytes; .txt is the reviewed data-only inventory format.
    shutil.copyfile(source/'chat_template.jinja',data/'adapter/chat_template.txt')
    (data/'checkpoint_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    shutil.copyfile(base/'README.md',data/'base_license.txt')
    files=[]
    for path in sorted(data.rglob('*')):
        if path.is_file():
            fmt={'.safetensors':'safetensors','.json':'json','.txt':'text'}[path.suffix]
            files.append({'path':path.relative_to(data).as_posix(),'role':'weights' if fmt=='safetensors' else 'config',
                          'format':fmt,'bytes':path.stat().st_size,'sha256':sha256(path)})
    pair=model_id=='satquery_cdvqa_v1'
    spec={'representation':'rgb','modality':'optical','bands':['red','green','blue'],
          'band_indices':[1,2,3],'allow_extra_bands':True,'max_width':100000,'max_height':100000,
          'resolution_notes':'Observed explicit RGB mapping; bounded whole-scene nearest view <=512px, original metadata retained.',
          'color_space':'sensor_rgb','scaling':{'version':'1.0.0','scale':[1/255]*3,'offset':[0]*3,'mean':[0]*3,'std':[1]*3,
          'provenance':'uint8 RGB /255; non-byte display percentiles recorded per execution by fixed LoRA adapter.'}}
    progress=audit['progress']
    card=ModelMetadata.model_validate({'model_id':model_id,'version':'1.0.0','adapter_id':'smolvlm_lora_cpu_v1',
        'artifact_kind':'trained_export','tasks':[IDENTITIES[model_id][0]],
        'inputs':[dict(spec,role=r) for r in (['before','after'] if pair else ['image'])],
        'preprocessing_version':'1.0.0','output_schema':'satquery.prediction.v1','files':files,
        'provenance':{'source':'User-supplied preserved Kaggle LoRA '+IDENTITIES[model_id][1],
            'license':'Base Apache-2.0; adapter and training-data rights require operator review',
            'license_reference':'base_license.txt; original user-owned training source/dataset terms remain unresolved',
            'training_run':IDENTITIES[model_id][1], 'base_model_revision':BASE_REVISION,
            'dataset_split_reference':'Checkpoint progress: '+('manifest_sha256' if pair else 'order_hash')+'; NOT independently verified geographic split evidence',
            'split_manifest_sha256':progress['manifest_sha256' if pair else 'order_hash'],
            'metrics_scope':'reported_not_locally_reproduced'},
        'runtime':{'device':'cpu','memory_bytes':3*1024**3,
            'dependencies':{'python':platform.python_version(),**{n:importlib.metadata.version(n) for n in ['torch','transformers','peft','safetensors','Pillow']}},
            'notes':'CPU float32, batch1, <=2 RGB512 images. Optical <=1024 input /192 new tokens; CDVQA <=512 input /48 new tokens. Conservative memory budget; measured peak ~1.5 GB in local smoke, not a hard bound.'}})
    inspect_artifacts(card,data)
    (destination/'metadata.json').write_text(card.model_dump_json(indent=2),encoding='utf-8')
    approval=RegistrationApproval(reviewed_by='pending operator review',reference='No automatic approval; inspect checkpoint, license, prompt parity and real inference evidence.')
    (destination/'approval.pending.json').write_text(approval.model_dump_json(indent=2),encoding='utf-8')
    return card,data


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault',type=Path,required=True)
    parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--destination',type=Path,required=True)
    parser.add_argument('--model',choices=list(IDENTITIES),required=True)
    args=parser.parse_args()
    card,_=export_lora(args.vault,args.base,args.destination,args.model)
    print(json.dumps({'model_id':card.model_id,'files_verified':len(card.files),'execution_approved':False}))


if __name__=='__main__':
    main()
