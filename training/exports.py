"""Data-only export inventories. Integrity is not scientific or runtime approval."""
import argparse,hashlib,json
from pathlib import Path
from types import SimpleNamespace
from backend.app.ai.registry import inspect_artifacts
from backend.app.schemas.models import ModelFile
from backend.app.pipeline.files import safe_path,digest,canonical
from training.contracts import read_json

def inventory(directory):
    root=safe_path(Path(directory).absolute());files=[];total=0
    for path in sorted(root.rglob('*')):
        safe_path(path)
        if path.is_dir():continue
        name=path.relative_to(root).as_posix()
        if path.suffix not in ('.json','.txt','.safetensors') or any(s in name.lower() for s in ('secret','credential','access_token','manifest.key')):raise ValueError('Only reviewed data-only model resources may be exported')
        sha,size=digest(path,2*1024**3);total+=size
        if len(files)>=128 or total>4*1024**3:raise ValueError('Export budget exceeded')
        fmt={'.json':'json','.txt':'text','.safetensors':'safetensors'}[path.suffix]
        files.append(ModelFile(path=name,sha256=sha,bytes=size,format=fmt,role='weights' if fmt=='safetensors' else 'config'))
    if not any(f.role=='weights' for f in files):raise ValueError('Weights required')
    inspect_artifacts(SimpleNamespace(files=files),root)
    return [f.model_dump(mode='json') for f in files]

def verify(directory,expected):
    if inventory(directory)!=expected:raise ValueError('Export inventory differs: missing, extra or tampered file')
    return {'integrity_verified':True,'approved':False,'runtime_verified':False}

def seal(directory,provenance,destination):
    required={'run_id','base_revision','base_license_reference','manifest_sha256','preprocessing','dependencies','evaluation_sha256','limitations'}
    if not required<=provenance.keys():raise ValueError('Incomplete export provenance')
    if not provenance['limitations']:raise ValueError('Explicit limitations required')
    result={'schema_version':'satquery.training-export.v1','files':inventory(directory),'provenance':provenance,'approved':False,'runtime_verified':False,'scientific_acceptance_verified':False}
    with Path(destination).open('x',encoding='utf-8') as out:json.dump(result,out,indent=2,allow_nan=False)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',required=True);p.add_argument('--inventory',required=True);a=p.parse_args()
    expected=read_json(a.inventory);print(json.dumps(verify(a.directory,expected['files'])))
if __name__=='__main__':main()
