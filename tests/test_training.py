"""Software fixtures only. These tests never train or execute an AI model."""
import copy,hashlib,json,struct
from pathlib import Path
import numpy as np
import pytest,rasterio
from rasterio.transform import from_origin
from training.contracts import Manifest,Experiment,read_json
from training.audit import audit,pixels
from training.exports import inventory,verify,seal
from training.objectives import answer_labels,sample_order,score
from training.kaggle import command,exact_ref,prepare,submission,execute
from backend.app.ai.kaggle_auth import credential_available
from backend.app.pipeline.files import canonical

@pytest.fixture
def dataset(tmp_path):
    rows=[]
    for i,split in enumerate(['train','validation','test']):
        path=tmp_path/f'{split}.tif'
        with rasterio.open(path,'w',driver='GTiff',width=4,height=4,count=3,dtype='uint8',crs='EPSG:32643',transform=from_origin(i*100,100,10,10)) as ds:
            ds.write(np.full((3,4,4),i+1,dtype='uint8'))
            for n,b in enumerate(['red','green','blue'],1):ds.set_band_description(n,b)
        data=path.read_bytes();rows.append({'id':split,'group':split,'split':split,'task':'binary','question':'Is water visible?','answer':'yes','visually_answerable':True,'images':[{'path':path.name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}]})
    spec={'role':'image','representation':'rgb','modality':'optical','bands':['red','green','blue'],'band_indices':[1,2,3],'max_width':64,'max_height':64,'resolution_notes':'synthetic fixture','color_space':'sRGB','scaling':{'version':'1.0.0','scale':[1/255]*3,'offset':[0]*3,'mean':[0]*3,'std':[1]*3,'provenance':'software fixture uint8'},'require_crs':True}
    return {'dataset':'software-fixture','revision':'1','license_reference':'synthetic','license_reviewed':True,'group_definition':'separate synthetic rectangles','preprocessing':spec,'records':rows},tmp_path

def test_audit_counts_and_provenance(dataset):
    m,root=dataset;r=audit(m,root)
    assert r['unique_images']==3 and r['records']==3 and not r['training_executed']
    assert r['manifest_sha256']==hashlib.sha256(canonical(Manifest.model_validate(m))).hexdigest()

@pytest.mark.parametrize('field,value',[('group','train'),('id','train')])
def test_record_leakage(dataset,field,value):
    m,_=dataset;m['records'][1][field]=value
    with pytest.raises(ValueError):Manifest.model_validate(m)

def test_hash_leakage(dataset):
    m,_=dataset;m['records'][1]['images']=m['records'][0]['images']
    with pytest.raises(ValueError):Manifest.model_validate(m)

@pytest.mark.parametrize('path',['../x.tif','C:/x.tif','/x.tif','x\\y.tif'])
def test_training_path_traversal(dataset,path):
    m,root=dataset;m['records'][0]['images'][0]['path']=path
    with pytest.raises(ValueError):audit(m,root)

def test_image_tamper(dataset):
    m,root=dataset;(root/'train.tif').write_bytes(b'changed')
    with pytest.raises(ValueError):audit(m,root)

def test_geography_leakage(dataset):
    m,root=dataset;p=root/'validation.tif'
    with rasterio.open(p,'r+') as ds:ds.transform=from_origin(5,100,10,10)
    b=p.read_bytes();m['records'][1]['images'][0].update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    with pytest.raises(ValueError,match='Geographic overlap'):audit(m,root)

def test_decoded_duplicates(dataset):
    m,root=dataset;p=root/'validation.tif'
    with rasterio.open(p,'r+') as ds:ds.write(np.ones((3,4,4),dtype='uint8'))
    b=p.read_bytes();m['records'][1]['images'][0].update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    with pytest.raises(ValueError,match='pixel duplicate'):audit(m,root)

@pytest.mark.parametrize('mutation',['band','range','nodata'])
def test_preprocessing_fail_closed(dataset,mutation):
    m,root=dataset;p=root/'train.tif'
    with rasterio.open(p,'r+') as ds:
        if mutation=='band':ds.set_band_description(1,'NIR')
        if mutation=='nodata':ds.nodata=1
    if mutation=='range':m['preprocessing']['scaling']['scale']=[500]*3
    with pytest.raises(ValueError):pixels(p,Manifest.model_validate(m).preprocessing)

def test_answer_only_labels():
    assert answer_labels([1,2,3,4],[1,2],{4})==[-100,-100,3,-100]
    with pytest.raises(ValueError):answer_labels([1,2],[9],set())
    with pytest.raises(ValueError):answer_labels([1,2],[1,2],set())


def test_explicit_training_precision_contract():
    config=dict(run_id='optical-v5-preflight',base_revision='a'*40,base_license_reference='reviewed',
        manifest_sha256='b'*64,dependencies={k:'1.0.0' for k in ['torch','transformers','peft','safetensors','Pillow']})
    assert Experiment.model_validate(config).precision=='float32'
    assert Experiment.model_validate({**config,'precision':'float16'}).loss_scale==128
    for invalid in [{'precision':'bfloat16'},{'loss_scale':0},{'loss_scale':float('nan')}]:
        with pytest.raises(ValueError):Experiment.model_validate({**config,**invalid})


def test_legacy_resume_hash_only_for_unchanged_float32_math():
    from training.contracts import compatible_config_hashes
    cfg=Experiment(run_id='old-experiment',base_revision='a'*40,base_license_reference='test',
        manifest_sha256='b'*64,dependencies={k:'1.0.0' for k in ['torch','transformers','peft','safetensors','Pillow']})
    legacy={k:v for k,v in cfg.model_dump(mode='json').items() if k not in ('precision','loss_scale','balance_answers')}
    oldhash=hashlib.sha256(canonical(legacy)).hexdigest()
    assert oldhash in compatible_config_hashes(cfg)
    assert oldhash not in compatible_config_hashes(cfg.model_copy(update={'precision':'float16'}))
    assert oldhash not in compatible_config_hashes(cfg.model_copy(update={'balance_answers':True}))

def test_balanced_sampling_deterministic(dataset):
    m,_=dataset;records=Manifest.model_validate(m).records
    assert sample_order(records,7,10,20)==sample_order(records,7,10,20)
    assert len(sample_order(records,7,11,20))==20


def test_answer_balance_does_not_follow_majority_prior():
    from types import SimpleNamespace
    rows=[SimpleNamespace(task='binary',question='Water visible?',answer='yes') for _ in range(90)]
    rows += [SimpleNamespace(task='binary',question='Water visible?',answer='no') for _ in range(10)]
    balanced=sample_order(rows,42,1,1000,balance_answers=True)
    assert 400<sum(r.answer=='yes' for r in balanced)<600
    assert balanced==sample_order(rows,42,1,1000,balance_answers=True)
    assert sum(r.answer=='yes' for r in sample_order(rows,42,1,1000))>800


def test_versioned_experiment_requires_holdout_and_correct_task(dataset):
    from training.prepare_experiment import prepare
    manifest,root=dataset
    dependencies={k:'1.0.0' for k in ['torch','transformers','peft','safetensors','Pillow']}
    result=prepare('optical-v5',manifest,root,dependencies,'a'*40,'synthetic test license')
    assert result['experiment']['steps']==4 and result['experiment']['precision']=='float16'
    assert not result['training_executed'] and not result['approved']
    with pytest.raises(ValueError,match='Task'):
        prepare('cdvqa-v2',manifest,root,dependencies,'a'*40,'synthetic')
    manifest['records']=manifest['records'][:2]
    with pytest.raises(ValueError,match='test split'):
        prepare('optical-v5',manifest,root,dependencies,'a'*40,'synthetic')

def test_invalid_predictions_count_as_incorrect(dataset):
    m,_=dataset;r=score(Manifest.model_validate(m).records,{'train':'maybe','validation':'yes'})
    assert r['binary']['samples']==3 and r['binary']['exact_match']==pytest.approx(1/3)

def tensor(path):
    head=json.dumps({'w':{'dtype':'F32','shape':[1],'data_offsets':[0,4]}}).encode()
    path.write_bytes(struct.pack('<Q',len(head))+head+struct.pack('<f',1.0))

def test_export_integrity_not_approval(tmp_path):
    tensor(tmp_path/'model.safetensors');(tmp_path/'config.json').write_text('{}')
    files=inventory(tmp_path);r=verify(tmp_path,files)
    assert r=={'integrity_verified':True,'approved':False,'runtime_verified':False}
    (tmp_path/'config.json').write_text('{"changed":true}')
    with pytest.raises(ValueError):verify(tmp_path,files)

@pytest.mark.parametrize('name',['model.pt','source.py','access_token.txt','credentials.json'])
def test_unsafe_export_resources(tmp_path,name):
    tensor(tmp_path/'model.safetensors');(tmp_path/name).write_text('{}')
    with pytest.raises(ValueError):inventory(tmp_path)

def test_malformed_safetensors(tmp_path):
    (tmp_path/'model.safetensors').write_bytes(b'invalid')
    with pytest.raises(ValueError):inventory(tmp_path)

def test_export_provenance_required(tmp_path):
    with pytest.raises(ValueError):seal(tmp_path,{},tmp_path/'out.json')

@pytest.mark.parametrize('action',['status','logs','files','pull'])
def test_exact_kaggle_version(action,tmp_path):
    c=command(action,'altafshaikh7781/satquery-ai-training',7,tmp_path)
    assert 'altafshaikh7781/satquery-ai-training/7' in c
    with pytest.raises(ValueError):command(action,'altafshaikh7781/satquery-ai-training',None,tmp_path)

@pytest.mark.parametrize('name',['evil/notebook','altafshaikh7781/../../x',';powershell'])
def test_kaggle_identity_rejected(name):
    with pytest.raises(ValueError):exact_ref(name,1)

def no_credentials(monkeypatch,tmp_path):
    monkeypatch.setattr(Path,'home',lambda:tmp_path)
    monkeypatch.setenv('KAGGLE_CONFIG_DIR',str(tmp_path))
    for name in ['KAGGLE_API_TOKEN','KAGGLE_API_V1_TOKEN','KAGGLE_USERNAME','KAGGLE_KEY']:monkeypatch.delenv(name,raising=False)

def test_missing_credentials_no_process(monkeypatch,tmp_path):
    no_credentials(monkeypatch,tmp_path)
    monkeypatch.setattr('subprocess.run',lambda *a,**k:pytest.fail('No subprocess without credentials'))
    with pytest.raises(ValueError,match='KAGGLE_AUTH_REQUIRED'):execute('python',['kernels','list'])

@pytest.mark.parametrize('name',['access_token','access_token.txt','credentials.json'])
def test_documented_private_auth_sources(monkeypatch,tmp_path,name):
    no_credentials(monkeypatch,tmp_path);(tmp_path/'.kaggle').mkdir();(tmp_path/'.kaggle'/name).write_text('synthetic credential fixture')
    assert credential_available()

def test_private_bundle_preserves_existing_notebook(tmp_path):
    repo=Path(__file__).resolve().parents[1]
    launch={k:'/kaggle/input/reviewed/'+k for k in ['config','manifest','root','base','base_inventory']}
    out=tmp_path/'job';meta=prepare(repo,out,launch,['owner/reviewed'])
    assert meta['id'].startswith('altafshaikh7781/satquery-experiment-') and meta['is_private'] and not meta['enable_internet']
    compile((out/'job.py').read_text(),'job.py','exec')
    assert submission(out)[:2]==['kernels','push']
    (out/'job.py').write_text('print("tampered")')
    with pytest.raises(ValueError):submission(out)
    with pytest.raises(FileExistsError):prepare(repo,out,launch,['owner/reviewed'])

def test_bundle_rejects_unreviewed_paths(tmp_path):
    with pytest.raises(ValueError):prepare(tmp_path,tmp_path/'job',{'config':'../../secret'},[])

def test_duplicate_json_keys(tmp_path):
    p=tmp_path/'bad.json';p.write_text('{"a":1,"a":2}')
    with pytest.raises(ValueError):read_json(p)

@pytest.mark.parametrize('mutation',['reversed','same_hash','missing_time','one_image'])
def test_temporal_contract(dataset,mutation):
    m,_=dataset;r=m['records'][0];r['task']='change_vqa';r['images']=[copy.deepcopy(m['records'][0]['images'][0]),copy.deepcopy(m['records'][1]['images'][0])]
    # The second file must be unique to this temporal training split.
    m['records']= [r,m['records'][2]];m['records'][1]['split']='validation'
    r['images'][0]['acquired']='2020-01-01T00:00:00Z';r['images'][1]['acquired']='2021-01-01T00:00:00Z'
    if mutation=='reversed':r['images'].reverse()
    if mutation=='same_hash':r['images'][1]['sha256']=r['images'][0]['sha256']
    if mutation=='missing_time':r['images'][1]['acquired']=None
    if mutation=='one_image':r['images']=r['images'][:1]
    with pytest.raises(ValueError):Manifest.model_validate(m)

def test_temporal_grid_rejected(dataset):
    m,root=dataset;r=m['records'][0];r['task']='change_vqa';r['images']=[copy.deepcopy(m['records'][0]['images'][0]),copy.deepcopy(m['records'][1]['images'][0])]
    m['records']=[r,m['records'][2]];m['records'][1]['split']='validation'
    r['images'][0]['acquired']='2020-01-01T00:00:00Z';r['images'][1]['acquired']='2021-01-01T00:00:00Z'
    with pytest.raises(ValueError,match='Temporal grids'):audit(m,root)

@pytest.mark.parametrize('field',['license_reviewed','visually_answerable'])
def test_unreviewed_data_not_training_ready(dataset,field):
    m,_=dataset
    if field=='license_reviewed':m[field]=False
    else:m['records'][0][field]=False
    with pytest.raises(ValueError):Manifest.model_validate(m)

def test_caption_score_never_claims_quality(dataset):
    m,_=dataset;m['records'][0]['task']='caption'
    r=score(Manifest.model_validate(m).records,{'train':'a caption'})
    assert r['caption']['exact_match'] is None

def test_wrong_kaggle_account_refused(monkeypatch,tmp_path):
    from types import SimpleNamespace
    monkeypatch.setattr('training.kaggle.credential_available',lambda:True)
    replies=iter([SimpleNamespace(returncode=0,stdout='2.2.5'),SimpleNamespace(returncode=0,stdout='SATQUERY_ACCOUNT:another_account')])
    monkeypatch.setattr('subprocess.run',lambda *a,**k:next(replies))
    with pytest.raises(ValueError,match='KAGGLE_ACCOUNT'):execute('python',['kernels','list'])

def test_handoff_does_not_enable_runtime(tmp_path):
    from training.handoff import validate
    from backend.app.schemas.models import ModelMetadata
    tensor(tmp_path/'model.safetensors');files=inventory(tmp_path)
    spec={'role':'image','representation':'rgb','modality':'optical','bands':['red','green','blue'],'band_indices':[1,2,3],'max_width':8,'max_height':8,'resolution_notes':'fixture','color_space':'sRGB','scaling':{'version':'1.0.0','scale':[1]*3,'offset':[0]*3,'mean':[0]*3,'std':[1]*3,'provenance':'fixture'}}
    card=ModelMetadata(model_id='software_fixture',version='1.0.0',adapter_id='smolvlm_merged_cpu_v1',artifact_kind='trained_export',tasks=['vqa'],inputs=[spec],preprocessing_version='1.0.0',output_schema='satquery.prediction.v1',files=files,provenance={'source':'synthetic contract test; not a trained model','license':'test','license_reference':'test','training_run':'fixture','base_model_revision':'a'*40,'dataset_split_reference':'test','split_manifest_sha256':'b'*64,'validation_reference':'fixture','metrics_scope':'software_fixture'},runtime={'device':'cpu','memory_bytes':1024,'dependencies':{},'notes':'fixture'})
    export={'files':files,'provenance':{'base_revision':'a'*40,'manifest_sha256':'b'*64,'preprocessing':card.inputs[0].model_dump(mode='json')}}
    result=validate(card.model_dump(mode='json'),tmp_path,export)
    assert result['handoff_contract_valid'] and not result['approved'] and not result['runtime_verified']
    export['provenance']['base_revision']='c'*40
    with pytest.raises(ValueError):validate(card.model_dump(mode='json'),tmp_path,export)

@pytest.mark.parametrize('notebook',['other/account','altafshaikh7781/../../x'])
def test_provisioning_notebook_scope(notebook):
    from backend.app.ai.provisioning import discover
    with pytest.raises(ValueError):discover(1,notebook)
