"""Operator-only, hash-pinned standalone release. Standard library only."""
import hashlib
import json
import os
from pathlib import Path

MODEL = 'satquery-fusion-v1'
MANIFEST = 'b72194255ead63a5d46448e32a506773faf49f5d23696c6f029643c23605155f'
ADAPTER = 'ae7fcbd18f293af93b26c88371c57088feba1f2be934d84b0e415ae0f2b99633'
INDEX = 'STANDALONE_SHA256_MANIFEST.json'
WEIGHTS = 'adapter/adapter_model.safetensors'
ROOT = Path(os.getenv('SATQUERY_FUSION_ROOT') or Path(__file__).resolve().parents[4]/'SatQuery-ModelVault'/'Fusion-V1')
PYTHON = ROOT/'.venv-fusion'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
DIRECTORY = ROOT/'standalone_release'/'model'


def inventory():
    if not ROOT.is_absolute() or not PYTHON.is_file():
        raise ValueError('Missing private Fusion interpreter.')
    data = (DIRECTORY/INDEX).read_bytes()
    if hashlib.sha256(data).hexdigest() != MANIFEST:
        raise ValueError('Unexpected Fusion manifest.')
    files = json.loads(data)['files']
    if len(files) != 31 or files[WEIGHTS]['sha256'] != ADAPTER:
        raise ValueError('Incorrect Fusion adapter.')
    return files


def verify():
    files = inventory()
    for item in DIRECTORY.rglob('*'):
        if item.is_symlink() or item.is_junction():
            raise ValueError('Unexpected release link.')
        if item.parent == DIRECTORY/'__pycache__' and item.suffix == '.pyc':
            continue  # never imported; worker executes only the pinned source bytes
        if item.is_file() and item.relative_to(DIRECTORY).as_posix() not in {*files, INDEX}:
            raise ValueError('Unlisted release file.')
    for name, entry in files.items():
        with (DIRECTORY/name).open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest() != entry['sha256']:
                raise ValueError('Unexpected Fusion release digest.')
    return files


def export(destination):
    from backend.app.schemas.models import ModelMetadata, RegistrationApproval
    files = verify()
    inputs = []
    for role, bands in [('optical',['B04','B03','B02']), ('sar',['VV','VH'])]:
        n = len(bands)
        inputs.append(dict(role=role, modality=role, representation='rgb' if n==3 else 'sar',
            color_space='sensor_rgb' if n==3 else None, sar_representation='encoded_uint8' if n==2 else None,
            bands=bands, band_indices=list(range(1,n+1)), allow_extra_bands=n==2,
            exact_width=120, exact_height=120, max_width=120, max_height=120,
            resolution_notes='Encoded patch only; no physical resolution inferred.',
            scaling=dict(version='1.0.0',scale=[1]*n,offset=[0]*n,mean=[0]*n,std=[1]*n,
                         provenance='Standalone encoded uint8 contract; no calibration')))
    card = ModelMetadata(model_id=MODEL,version='1.0.0',adapter_id='fusion_v1',artifact_kind='trained_export',
        tasks=['optical_sar'],preprocessing_version='1.0.0',output_schema='satquery.prediction.v1',
        files=[dict(path=WEIGHTS,role='weights',format='safetensors',sha256=ADAPTER,bytes=files[WEIGHTS]['size_bytes']),
               dict(path=INDEX,role='config',format='json',sha256=MANIFEST,bytes=(DIRECTORY/INDEX).stat().st_size)],
        inputs=inputs,provenance=dict(source='SmolVLM-500M-Instruct + Fusion V1 LoRA',
            license='Private research only; no redistribution authorization',license_reference='MODEL_RELEASE_CONFIG.json',
            training_run='Fusion V1 checkpoint 3612',base_model_revision='753c1752602b5e739af7a7fa6947a635051897a3',
            dataset_split_reference='EVALUATION_ASSET_VERIFICATION source manifest; not a new split',
            split_manifest_sha256='e515676ffc1eada02aebc971bce8e8f647234e4fa68e47ce83b00c63ca69c57e',
            metrics_scope='reported_not_locally_reproduced'),
        runtime=dict(device='cpu',memory_bytes=3*1024**3,dependencies={},
                     notes='Isolated Fusion interpreter; launcher selects CPU or CUDA.'))
    destination.mkdir(parents=True,exist_ok=False)
    (destination/'metadata.json').write_text(card.model_dump_json(indent=2))
    (destination/'approval.pending.json').write_text(RegistrationApproval(reviewed_by='pending',reference='Private operator review required').model_dump_json(indent=2))


if __name__=='__main__':
    import sys
    export(Path(sys.argv[1]))
