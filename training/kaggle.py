"""Operator CLI for private versioned Kaggle jobs. No automatic promotion."""
import argparse,hashlib,json,re,subprocess,sys,uuid
from pathlib import Path
from backend.app.ai.kaggle_auth import credential_available
from backend.app.pipeline.files import safe_path,canonical
from training.contracts import read_json

OWNER='altafshaikh7781'
VERSION='2.2.5'

def exact_ref(notebook,version):
    if not re.fullmatch(OWNER+r'/[a-z0-9][a-z0-9-]{2,100}',notebook) or type(version)!=int or version<1:raise ValueError('Exact owned notebook/version required')
    return f'{notebook}/{version}'

def command(action,notebook=None,version=None,directory=None):
    if action=='list':return ['kernels','list','--mine','--csv','--page-size','100']
    ref=exact_ref(notebook,version)
    if action in ('status','logs','files'):return ['kernels',action,ref]+(['--csv','--page-size','100'] if action=='files' else [])
    if action=='pull':return ['kernels','pull',ref,'--metadata','--path',str(directory)]
    raise ValueError('Unsupported operation')

def execute(python,args,timeout=120):
    if not credential_available():raise ValueError('KAGGLE_AUTH_REQUIRED: configure private credentials; no training submitted')
    probe=subprocess.run([str(python),'-c',"import importlib.metadata; print(importlib.metadata.version('kaggle'))"],capture_output=True,text=True,timeout=30)
    if probe.returncode or probe.stdout.strip()!=VERSION:raise ValueError('KAGGLE_CLIENT_VERSION: isolated reviewed kaggle==2.2.5 required')
    identity=subprocess.run([str(python),'-c',"from kaggle.api.kaggle_api_extended import KaggleApi; a=KaggleApi(); a.authenticate(); print('SATQUERY_ACCOUNT:'+str(a.config_values.get('username','')))"],capture_output=True,text=True,timeout=60)
    if identity.returncode or ('SATQUERY_ACCOUNT:'+OWNER) not in identity.stdout.splitlines():raise ValueError('KAGGLE_ACCOUNT: authenticated intended owner could not be verified')
    result=subprocess.run([str(python),'-m','kaggle.cli',*args],capture_output=True,text=True,timeout=timeout)
    if result.returncode:raise ValueError('KAGGLE_REMOTE_FAILURE: output suppressed to protect credentials; inspect private account configuration')
    return result.stdout

def prepare(repo,destination,launch,dataset_sources):
    # Explicit mounted paths only; no automatic dependencies, downloads or secrets.
    expected={'config','manifest','root','base','base_inventory'}
    if not expected<=set(launch) or set(launch)-expected-{'resume'}:raise ValueError('Explicit config/manifest/root/base/base_inventory mounts required')
    for value in launch.values():
        if not isinstance(value,str) or not value.startswith('/kaggle/input/') or '..' in value.split('/') or '\\' in value:raise ValueError('Read-only Kaggle input path required')
    if not dataset_sources or any(not re.fullmatch(r'[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+',s) for s in dataset_sources):raise ValueError('Explicit dataset sources required')
    root=safe_path(Path(destination).absolute());root.mkdir(parents=True,exist_ok=False)
    identifier='satquery-experiment-'+uuid.uuid4().hex
    sources={}
    for folder in ('training','backend'):
        for path in sorted((Path(repo)/folder).rglob('*.py')):
            safe_path(path.absolute());name=path.relative_to(repo).as_posix();sources[name]=path.read_text(encoding='utf-8-sig')
    if not sources or len(canonical(sources))>2*1024**2:raise ValueError('Source bundle budget exceeded')
    # All source names come from reviewed repository .py files, never remote archives.
    code='import json,sys,os\nfrom pathlib import Path\nos.environ["CUBLAS_WORKSPACE_CONFIG"]=":4096:8"\n'
    code+='sources=json.loads('+repr(json.dumps(sources))+')\n'
    code+='root=Path("/kaggle/working/satquery-source");root.mkdir(exist_ok=False)\n'
    code+='for name,text in sources.items():\n p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding="utf-8")\n'
    code+='sys.path.insert(0,str(root))\nfrom training.train_vlm import run\nfrom training.contracts import read_json\n'
    code+='launch='+repr(launch)+'\n'
    code+='run(read_json(launch["config"]),read_json(launch["manifest"]),launch["root"],launch["base"],read_json(launch["base_inventory"]),"/kaggle/working/experiment",resume=launch.get("resume"))\n'
    metadata={'id':OWNER+'/'+identifier,'title':identifier.replace('-',' '),'code_file':'job.py','language':'python','kernel_type':'script','is_private':True,'enable_gpu':True,'enable_internet':False,'dataset_sources':dataset_sources,'competition_sources':[],'kernel_sources':[],'model_sources':[]}
    for name,value in [('kernel-metadata.json',json.dumps(metadata,indent=2)),('job.py',code)]:
        with (root/name).open('x',encoding='utf-8') as out:out.write(value)
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}
    with (root/'submission.json').open('x',encoding='utf-8') as out:json.dump({'files':hashes,'submitted':False,'training_executed':False},out,indent=2)
    return metadata

def submission(directory):
    root=safe_path(Path(directory).absolute());meta=read_json(root/'kernel-metadata.json');record=read_json(root/'submission.json')
    if set(p.name for p in root.iterdir())!={'job.py','kernel-metadata.json','submission.json'}:raise ValueError('Unexpected submission file')
    if record['submitted'] or record['files']!={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in ('job.py','kernel-metadata.json')}:raise ValueError('Submission changed or already submitted')
    if not re.fullmatch(OWNER+r'/satquery-experiment-[0-9a-f]{32}',meta['id']) or meta.get('id_no') or meta.get('is_private') is not True or meta.get('enable_internet') is not False:raise ValueError('Only new private experiment identities allowed')
    return ['kernels','push','--path',str(root),'--timeout','21600']

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['check','list','status','logs','files','pull','prepare','submit']);p.add_argument('--python',default=str(Path('.cache/kaggle-tools/Scripts/python.exe').absolute()));p.add_argument('--notebook');p.add_argument('--version',type=int);p.add_argument('--directory');p.add_argument('--launch');p.add_argument('--dataset',action='append');a=p.parse_args()
    try:
        if a.action=='check':
            if not credential_available():raise ValueError('KAGGLE_AUTH_REQUIRED: no private credential source detected')
            print('Credential source present; authentication/account/compute still unverified.');return
        if a.action=='prepare':
            if not a.directory or not a.launch:p.error('prepare requires --directory and --launch')
            meta=prepare(Path(__file__).resolve().parents[1],a.directory,read_json(a.launch),a.dataset);print(json.dumps({'id':meta['id'],'submitted':False}));return
        if a.action=='submit':
            args=submission(a.directory)
            # Exclusive receipt prevents duplicate submissions after uncertainty/failure.
            receipt=Path(a.directory).parent/(Path(a.directory).name+'.attempt.json')
            with receipt.open('x') as out:json.dump({'attempted':True,'completion_verified':False},out)
        else:
            if a.action=='pull':safe_path(Path(a.directory).absolute()).mkdir(parents=True,exist_ok=False)
            args=command(a.action,a.notebook,a.version,a.directory)
        result=execute(a.python,args)
        # CLI logs may contain secrets emitted by notebook code: store privately, never echo.
        root=Path('.cache/kaggle-evidence');root.mkdir(parents=True,exist_ok=True)
        target=root/(uuid.uuid4().hex+'.txt');target.write_text(result,encoding='utf-8')
        print(json.dumps({'command_completed':True,'evidence_path':str(target),'training_completed':False,'approved':False}))
    except (ValueError,subprocess.TimeoutExpired) as exc:raise SystemExit(str(exc) if isinstance(exc,ValueError) else 'KAGGLE_TIMEOUT: remote state uncertain; inspect exact saved version before retry') from None
if __name__=='__main__':main()
