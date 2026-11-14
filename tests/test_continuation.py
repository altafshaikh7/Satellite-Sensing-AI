"""Software-only continuation verification; no learned model accuracy claims."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import threading
import time
import numpy as np
import pytest
from backend.app.ai.smolvlm import optical_pixels,prompt_for,decoded_prediction,SmolVLMAdapter
from backend.app.ai.handoff import verify_preprocessing_parity,verify_tensor_inventory
from backend.app.ai.preprocessing import PreparedArray
from backend.app.ai.runtime import adapter_catalog
from backend.app.pipeline.files import PipelineError
from backend.app.schemas.models import InferenceRequest,RegistrationApproval
from backend.app.schemas.pipeline import Job
from backend.app.pipeline.jobs import JobExecutor
from backend.app.benchmark import evaluate,DatasetManifest
from test_application import application,raster_bytes,upload
from test_models import card,approval,tensor_fixture


def req(**changes):
    return InferenceRequest(model_id='optical',model_version='1.0.0',task='vqa',preprocessing_version='1.0.0',question='Software fixture question',**changes)


def test_smol_pixels_and_prompts():
    p=PreparedArray(np.array([[[0]],[[.5]],[[1]]],dtype='float32'),np.ones((3,1,1),bool),{})
    assert optical_pixels(p).tolist()==[[[0,128,255]]]
    assert 'exactly yes or no' in prompt_for(req(answer_kind='binary'))
    p.values[0,0,0]=-1
    with pytest.raises(PipelineError):optical_pixels(p)


@pytest.mark.parametrize('text',['maybe','yes because','1'])
def test_smol_rejects_nonbinary_generation(text):
    with pytest.raises(PipelineError):decoded_prediction(text,req(answer_kind='binary'),'1'*32)


def test_smol_mcq_and_explicit_runtime_gate(approval):
    request=req(answer_kind='mcq',options=['fixture A','fixture B'])
    value=decoded_prediction('fixture B',request,'1'*32)
    assert value.selected_option==1 and value.confidence.kind=='unavailable'
    with pytest.raises(PipelineError):decoded_prediction('B',request,'1'*32)
    assert not adapter_catalog(approval)
    approved=approval.model_copy(update={'adapter_runtime_verified':True})
    assert adapter_catalog(approved)['smolvlm_merged_cpu_v1'] is SmolVLMAdapter


def test_smol_rejects_undeclared_or_unmerged_export(card,tmp_path):
    card=card.model_copy(update={'tasks':['vqa']})
    (tmp_path/'adapter_config.json').write_text('{}')
    with pytest.raises(PipelineError) as exc:SmolVLMAdapter().load(card,tmp_path)
    assert exc.value.code=='MODEL_INVENTORY'


def test_real_tensor_inventory_and_parity(card,tmp_path):
    (tmp_path/card.files[0].path).write_bytes(tensor_fixture())
    handoff={'family':'siamese_change','implementation_revision':'test-only','source_sha256':'0'*64,
        'tensor_shapes':{'fixture':[1]},'forward_contract':'software fixture','preprocessing_reference':'fixture','output_semantics':'no model inference'}
    assert verify_tensor_inventory(card,tmp_path,handoff)['tensor_count']==1
    handoff['tensor_shapes']={'fixture':[2]}
    with pytest.raises(PipelineError):verify_tensor_inventory(card,tmp_path,handoff)
    assert verify_preprocessing_parity([1,2],[1,2])['maximum_absolute_error']==0
    with pytest.raises(PipelineError):verify_preprocessing_parity([1,2],[1,3])


def test_parity_cannot_discard_imaginary_components():
    with pytest.raises(PipelineError) as exc:
        verify_preprocessing_parity([1+2j],[1+3j])
    assert exc.value.code=='PREPROCESSING_PARITY'


def test_active_cancel_terminates_real_subprocess(application,raster_bytes,monkeypatch):
    import backend.app.pipeline.runner as runner
    app,client,headers=application;identity=upload(client,headers[0],raster_bytes)
    service=app.state.service_for('alice');manager=service.executor.lifecycle
    job_id=manager.submit(Job(operation='inspect',image_ids=[identity]))
    original=runner.subprocess.Popen;started=threading.Event();children=[]
    def slow_child(command,**kwargs):
        child=original([command[0],'-c',"import time; time.sleep(30)"],**kwargs)
        children.append(child);started.set();return child
    monkeypatch.setattr(runner.subprocess,'Popen',slow_child)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(manager.run,job_id)
        assert started.wait(5)
        result=manager.request_cancel(job_id)
        assert result['state']=='cancellation_requested'
        outcome=future.result(timeout=10)
    assert not outcome.success and outcome.error.code=='CANCELLED' and outcome.prediction is None
    assert manager.get(job_id).lifecycle=='cancelled' and children[0].poll() is not None
    assert service.executor.verify(outcome.job_id)==outcome
    assert service.storage.state.snapshot()['reservations']==0
    assert not (service.storage.root/'jobs'/outcome.job_id/'work').exists()


def test_retry_actual_crashed_worker_via_owned_api(application,raster_bytes,monkeypatch):
    import backend.app.pipeline.runner as runner
    app,client,headers=application;h=headers[0];identity=upload(client,h,raster_bytes)
    plan=client.post('/api/plans',headers=h,json={'question':'Inspect metadata','image_ids':[identity]}).json()
    analysis=client.post('/api/plans/'+plan['plan_id']+'/submit',headers=h).json()['analysis_id']
    original=runner.subprocess.Popen
    def crash(command,**kwargs):return original([command[0],'-c','raise SystemExit(23)'],**kwargs)
    monkeypatch.setattr(runner.subprocess,'Popen',crash)
    result=client.post('/api/analyses/'+analysis+'/run',headers=h).json()
    assert result['steps'][0]['job']['lifecycle']=='failed'
    assert client.post('/api/analyses/'+analysis+'/retry',headers=headers[1]).status_code==404
    monkeypatch.setattr(runner.subprocess,'Popen',original)
    assert client.post('/api/analyses/'+analysis+'/retry',headers=h).status_code==200
    result=client.post('/api/analyses/'+analysis+'/run',headers=h).json()
    assert result['steps'][0]['job']['lifecycle']=='completed' and len(result['steps'][0]['job']['attempts'])==2


def test_statistics_and_owned_raster_download(application,raster_bytes):
    app,client,headers=application;h=headers[0];identity=upload(client,h,raster_bytes)
    plan=client.post('/api/operations/plan',headers=h,json={'operation':'statistics','image_ids':[identity]}).json()
    analysis=client.post('/api/plans/'+plan['plan_id']+'/submit',headers=h).json()['analysis_id']
    result=client.post('/api/analyses/'+analysis+'/run',headers=h).json()
    stats=result['steps'][0]['result']['validation']['bands'][0]
    assert stats['valid_pixels']==64 and stats['mean']==31.5 and sum(stats['histogram_counts'])==64
    grid={'crs':'EPSG:32643','transform':[10,0,500000,0,-10,2000000],'width':8,'height':8}
    response=client.post('/api/operations/plan',headers=h,json={'operation':'reproject','image_ids':[identity],'grid':grid})
    assert response.status_code==200,response.text
    analysis=client.post('/api/plans/'+response.json()['plan_id']+'/submit',headers=h).json()['analysis_id']
    assert client.post('/api/analyses/'+analysis+'/run',headers=h).json()['steps'][0]['job']['lifecycle']=='completed'
    url='/api/analyses/'+analysis+'/artifacts/0/0'
    assert client.get(url,headers=headers[1]).status_code==404
    downloaded=client.get(url,headers=h)
    assert downloaded.status_code==200 and downloaded.content[:4] in (b'II*\x00',b'MM\x00*')
    state=app.state.service_for('alice').trace(analysis)
    assert hashlib.sha256(downloaded.content).hexdigest()==state['steps'][0]['result']['outputs'][0]['sha256']


def manifest():
    return {'dataset':'synthetic','revision':'1','license_reference':'software test','group_definition':'synthetic groups',
        'samples':[{'id':'a','split':'train','group':'a','image_sha256':['0'*64],'task':'binary','reference':'yes'},
                   {'id':'b','split':'test','group':'b','image_sha256':['1'*64],'task':'binary','reference':'no'}]}


def test_manifest_scoring_and_leakage_cli(tmp_path):
    m=manifest();pred={'model_sha256':'2'*64,'processor_revision':'fixture','preprocessing_version':'1.0.0','scope':'software_fixture','predictions':{'b':'perhaps'}}
    assert evaluate(m,pred,'test')['invalid_response_rate']==1
    bad=manifest();bad['samples'][1]['group']='a'
    with pytest.raises(ValueError):DatasetManifest.model_validate(bad)
    bad=manifest();bad['samples'][1]['image_sha256']=['0'*64]
    with pytest.raises(ValueError):DatasetManifest.model_validate(bad)
    (tmp_path/'manifest.json').write_text(json.dumps(m));(tmp_path/'predictions.json').write_text(json.dumps(pred))
    result=subprocess.run([sys.executable,'-m','backend.app.benchmark','--manifest',str(tmp_path/'manifest.json'),
        '--predictions',str(tmp_path/'predictions.json'),'--split','test','--output',str(tmp_path/'report.json')],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    assert json.loads((tmp_path/'report.json').read_text())['samples']==1


def test_ndwi_actual_surface_reflectance_and_gate(application,tmp_path):
    import rasterio
    from rasterio.transform import from_origin
    app,client,headers=application;path=tmp_path/'water-index.tif'
    with rasterio.open(path,'w',driver='GTiff',width=2,height=2,count=2,dtype='float32',crs='EPSG:32643',transform=from_origin(500000,2000000,10,10)) as out:
        out.write(np.array([[[.6,.2],[0,-.1]],[[.2,.2],[0,.3]]],dtype='float32'))
        out.set_band_description(1,'B03');out.set_band_description(2,'B08')
        out.update_tags(MODALITY='multispectral',RADIOMETRIC_UNIT='surface_reflectance',CALIBRATION_REFERENCE='software fixture only')
    identity=upload(client,headers[0],path.read_bytes())
    service=app.state.service_for('alice');plan=service.plan({'question':'Calculate NDWI','image_ids':[identity]})
    assert plan['status']=='ready'
    analysis=service.submit(plan['plan_id']);result=service.run(analysis['analysis_id'])
    summary=result['steps'][0]['result']['validation']
    assert summary['operation']=='ndwi' and summary['mean']==pytest.approx(.25) and summary['valid_pixels']==2
    assert service.plan({'question':'Calculate NDVI','image_ids':[identity]})['steps'][0]['error']['code']=='NDVI_BANDS'


@pytest.mark.parametrize('operation',['statistics','ndvi','preview','preprocessing'])
def test_complex_samples_never_silently_cast_to_real(tmp_path,operation):
    import rasterio
    from rasterio.transform import from_origin
    from backend.app.schemas.raster import Limits
    from backend.app.geospatial.statistics import band_statistics
    from backend.app.geospatial.indices import ndvi_summary
    from backend.app.geospatial.preview import preview
    from backend.app.ai.preprocessing import read_prepared
    path=tmp_path/'complex.tif'
    with rasterio.open(path,'w',driver='GTiff',width=2,height=2,count=2,dtype='complex64',crs='EPSG:32643',transform=from_origin(500000,2000000,10,10)) as out:
        out.write(np.full((2,2,2),.2+.6j,dtype='complex64'))
        out.set_band_description(1,'B04');out.set_band_description(2,'B08')
        out.update_tags(MODALITY='multispectral',RADIOMETRIC_UNIT='surface_reflectance',CALIBRATION_REFERENCE='test-only invalid complex product')
    with pytest.raises(PipelineError) as exc:
        if operation=='preprocessing':read_prepared(path,{'band_indices':[1,2],'width':2,'height':2})
        else:{'statistics':band_statistics,'ndvi':ndvi_summary,'preview':preview}[operation](path,Limits(),None)
    assert exc.value.code=='COMPLEX_SAMPLES'


def test_queued_cancellation_is_terminal_and_idempotent(application,raster_bytes):
    app,client,headers=application;identity=upload(client,headers[0],raster_bytes)
    manager=app.state.service_for('alice').executor.lifecycle
    job_id=manager.submit(Job(operation='inspect',image_ids=[identity]))
    assert manager.request_cancel(job_id)['state']=='cancelled'
    assert manager.request_cancel(job_id)['state']=='cancelled'
    with pytest.raises(PipelineError):manager.run(job_id)
    assert manager.get(job_id).attempts==[]
