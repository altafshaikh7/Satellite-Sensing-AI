"""Synthetic API/workflow/import/evaluation tests, not satellite-model evaluation."""
import hashlib
import secrets
import json
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from fastapi.testclient import TestClient
from backend.app.api import create_app
from backend.app.service import classify, Query
from backend.app.pipeline.files import PipelineError
from backend.app.ai.importer import import_model
from backend.app.evaluation import vqa_metrics,segmentation_metrics,box_iou,assert_disjoint_groups
from test_models import card,approval,tensor_fixture


@pytest.fixture
def application(tmp_path):
    tokens=[secrets.token_urlsafe(32),secrets.token_urlsafe(32)]
    app=create_app(tmp_path/'users',secrets.token_bytes(32),{hashlib.sha256(tokens[0].encode()).hexdigest():'alice',hashlib.sha256(tokens[1].encode()).hexdigest():'bob'})
    return app,TestClient(app),[{'Authorization':'Bearer '+t} for t in tokens]


@pytest.fixture
def raster_bytes(tmp_path):
    path=tmp_path/'synthetic.tif'
    with rasterio.open(path,'w',driver='GTiff',width=8,height=8,count=3,dtype='uint16',crs='EPSG:32643',transform=from_origin(500000,2000000,10,10)) as out:
        out.write(np.arange(192,dtype='uint16').reshape(3,8,8));out.update_tags(MODALITY='optical',ACQUISITION_DATE='2025-01-01')
        for i,name in enumerate(['red','green','blue'],1):out.set_band_description(i,name)
    return path.read_bytes()


def upload(client,headers,data):
    response=client.post('/api/images',headers={**headers,'X-Raster-Extension':'.tif'},content=data)
    assert response.status_code==201,response.text
    return response.json()['image_id']


@pytest.mark.parametrize('query,expected,error',[
    ('Inspect metadata',['inspect'],None),('Describe the image',['caption'],None),
    ('Locate buildings',['grounding'],None),('What changed?',['change_vqa'],None),
    ('Produce a change mask',['change_detection'],None),('Analyze optical and SAR jointly',['optical_sar'],None),
    ('What is the SAR backscatter?',['sar_interpretation'],None),('What is in this image?',['vqa'],None),
    ('Inspect metadata then describe the image',['inspect','caption'],None),
    ('Describe metadata',[],'AMBIGUOUS_QUERY'),('help',[],'AMBIGUOUS_QUERY'),
    ('Execute python code',[],'UNSUPPORTED_QUERY'),('Weather forecast',[],'UNSUPPORTED_QUERY'),
    ('inspect;inspect;inspect;inspect;inspect',[],'WORKFLOW_LIMIT')])
def test_routing(query,expected,error):assert classify(query)==(expected,error)


def test_authentication_and_cross_origin(application):
    app,client,headers=application
    assert client.get('/api/images').status_code==401
    assert client.get('/api/status',headers={'Authorization':'Bearer '+'x'*40}).status_code==401
    assert client.get('/api/status',headers=headers[0]).json()['public_ready'] is False
    assert client.get('/api/images',headers={**headers[0],'Origin':'https://attacker.invalid'}).status_code==403
    assert client.get('/api/images',headers={**headers[0],'Host':'attacker.invalid'}).status_code==403


def test_upload_metadata_preview_and_user_isolation(application,raster_bytes):
    app,client,headers=application;identity=upload(client,headers[0],raster_bytes)
    owned=client.get('/api/images',headers=headers[0]).json()
    assert owned[0]['image_id']==identity and owned[0]['sha256']==hashlib.sha256(raster_bytes).hexdigest()
    assert client.get('/api/images',headers=headers[1]).json()==[]
    for route in [f'/api/images/{identity}',f'/api/images/{identity}/preview']:
        assert client.get(route,headers=headers[1]).status_code==404
    preview=client.get(f'/api/images/{identity}/preview',headers=headers[0])
    assert preview.status_code==200 and preview.content.startswith(b'\x89PNG\r\n\x1a\n')
    assert app.state.service_for('alice').storage.state.snapshot()['reservations']==0


def test_end_to_end_durable_metadata_analysis(application,raster_bytes):
    app,client,headers=application;h=headers[0];identity=upload(client,h,raster_bytes)
    plan=client.post('/api/plans',headers=h,json={'question':'Inspect metadata then inspect metadata','image_ids':[identity]}).json()
    assert plan['status']=='ready' and plan['steps'][1]['depends_on']==[0]
    submitted=client.post('/api/plans/'+plan['plan_id']+'/submit',headers=h)
    assert submitted.status_code==201,submitted.text
    analysis=submitted.json()['analysis_id']
    assert client.post('/api/plans/'+plan['plan_id']+'/submit',headers=h).json()['analysis_id']==analysis
    trace=client.post('/api/analyses/'+analysis+'/run',headers=h)
    assert trace.status_code==200,trace.text
    value=trace.json();assert all(s['job']['lifecycle']=='completed' for s in value['steps'])
    assert all(s['result']['prediction'] is None for s in value['steps'])
    assert value['plan']['input_hashes'][identity]==hashlib.sha256(raster_bytes).hexdigest()
    assert client.post('/api/analyses/'+analysis+'/run',headers=h).json()==value
    for route in ('','/report'):
        assert client.get('/api/analyses/'+analysis+route,headers=headers[1]).status_code==404
    report=client.get('/api/analyses/'+analysis+'/report',headers=h)
    assert report.status_code==200 and report.json()==value
    # New service object, same authenticated on-disk records.
    from backend.app.service import AnalysisService
    assert AnalysisService(app.state.service_for('alice').storage).trace(analysis)==value


def test_missing_model_and_invalid_pair_refuse_before_execution(application,raster_bytes):
    app,client,headers=application;h=headers[0];identity=upload(client,h,raster_bytes)
    for question,code in [('Describe image','MODEL_UNAVAILABLE'),('What changed?','INPUT_COUNT'),('What is SAR backscatter?','MODALITY_MISMATCH')]:
        plan=client.post('/api/plans',headers=h,json={'question':question,'image_ids':[identity]}).json()
        assert plan['status']=='blocked' and plan['steps'][0]['error']['code']==code
        assert client.post('/api/plans/'+plan['plan_id']+'/submit',headers=h).status_code==409
    second=upload(client,h,raster_bytes)
    plan=client.post('/api/plans',headers=h,json={'question':'What changed?','image_ids':[identity,second]}).json()
    assert plan['steps'][0]['error']['code']=='PAIR_INCOMPATIBLE'
    assert client.get('/api/capabilities',headers=h).json()==[]


def test_cancel_and_signed_plan_tamper(application,raster_bytes):
    app,client,headers=application;h=headers[0];identity=upload(client,h,raster_bytes)
    plan=client.post('/api/plans',headers=h,json={'question':'Inspect metadata','image_ids':[identity]}).json()
    analysis=client.post('/api/plans/'+plan['plan_id']+'/submit',headers=h).json()['analysis_id']
    assert len(client.post('/api/analyses/'+analysis+'/cancel',headers=h).json()['cancelled'])==1
    assert client.post('/api/analyses/'+analysis+'/run',headers=h).json()['steps'][0]['job']['lifecycle']=='cancelled'
    state=app.state.service_for('alice').storage.state
    with state.transaction() as db:db.execute('UPDATE records SET payload=? WHERE name=?',(b'{}','plan:'+plan['plan_id']))
    response=client.post('/api/plans/'+plan['plan_id']+'/submit',headers=h)
    assert response.status_code==409 and response.json()['error']['code']=='STATE_INTEGRITY'


def test_bad_upload_cleanup_and_benchmark_policy(application):
    app,client,headers=application;h=headers[0]
    assert client.post('/api/images',headers={**h,'X-Raster-Extension':'.png'},content=b'fake').status_code==415
    assert client.post('/api/images',headers={**h,'X-Raster-Extension':'.tif'},content=b'not TIFF').status_code==409
    assert app.state.service_for('alice').storage.state.snapshot()['reservations']==0
    assert client.get('/api/images',headers=h).json()==[]


def test_import_integrity_version_and_unavailable(application,card,approval,tmp_path):
    app,_,_=application;storage=app.state.service_for('alice').storage
    source=tmp_path/'export';source.mkdir();(source/card.files[0].path).write_bytes(tensor_fixture())
    status=import_model(storage,source,card,approval)
    assert status['artifacts']=='validated' and not status['available']
    with pytest.raises(PipelineError):import_model(storage,source,card,approval)
    assert storage.state.snapshot()['reservations']==0


def test_import_tampering_cleanup(application,card,approval,tmp_path):
    app,_,_=application;storage=app.state.service_for('alice').storage
    source=tmp_path/'export';source.mkdir();(source/card.files[0].path).write_bytes(b'bad')
    with pytest.raises(PipelineError):import_model(storage,source,card,approval)
    assert storage.state.snapshot()['reservations']==0
    assert not app.state.service_for('alice').registry.status(card.model_id,card.version)['registered']


def scope():return {'dataset':'synthetic','revision':'fixture-1','split':'test','split_sha256':'0'*64,'model_sha256':'1'*64,'scope':'software_fixture'}


def test_actual_metric_arithmetic_and_leakage():
    report=vqa_metrics([{'id':'a','task':'binary','target':'yes','prediction':' YES '},{'id':'b','task':'binary','target':'no','prediction':None}],scope())
    assert report['accuracy']==0.5 and report['invalid_response_rate']==0.5 and report['samples']==2
    report=segmentation_metrics([[1,1],[0,0]],[[1,0],[1,0]],[0,1],scope())
    assert report['classes']['1']['f1']==0.5 and report['classes']['1']['iou']==pytest.approx(1/3)
    assert box_iou([0,0,2,2],[1,0,3,2])==pytest.approx(1/3)
    assert assert_disjoint_groups(['a'],['b'],['c'])
    with pytest.raises(ValueError):assert_disjoint_groups(['a'],['a'],[])
    with pytest.raises(ValueError):segmentation_metrics([[9]],[[0]],[0,1],scope())


def test_ndvi_requires_observed_calibration_and_computes_actual_pixels(application,tmp_path):
    app,client,headers=application;h=headers[0];path=tmp_path/'reflectance.tif'
    with rasterio.open(path,'w',driver='GTiff',width=2,height=2,count=2,dtype='float32',crs='EPSG:32643',transform=from_origin(500000,2000000,10,10)) as out:
        out.write(np.array([[[.2,.2],[0,-.1]],[[.6,.2],[0,.3]]],dtype='float32'))
        out.set_band_description(1,'B04');out.set_band_description(2,'B08')
        out.update_tags(MODALITY='multispectral',RADIOMETRIC_UNIT='surface_reflectance',CALIBRATION_REFERENCE='synthetic software fixture, not actual sensor calibration')
    identity=upload(client,h,path.read_bytes())
    plan=client.post('/api/plans',headers=h,json={'question':'Calculate NDVI','image_ids':[identity]}).json()
    assert plan['status']=='ready'
    analysis=client.post('/api/plans/'+plan['plan_id']+'/submit',headers=h).json()['analysis_id']
    report=client.post('/api/analyses/'+analysis+'/run',headers=h).json()['steps'][0]['result']['validation']
    assert report['valid_pixels']==2 and report['excluded_pixels']==2 and report['mean']==pytest.approx(.25)
    with rasterio.open(path,'r+') as out:out.update_tags(RADIOMETRIC_UNIT='unknown')
    identity=upload(client,h,path.read_bytes())
    plan=client.post('/api/plans',headers=h,json={'question':'Calculate NDVI','image_ids':[identity]}).json()
    assert plan['steps'][0]['error']['code']=='NDVI_CALIBRATION'


def test_json_request_limit_and_missing_asset(application):
    app,client,headers=application
    assert client.post('/api/plans',headers=headers[0],json={'question':'x'*17000}).status_code==413
    assert client.post('/api/plans',headers=headers[0],json={'question':'Inspect metadata','image_ids':['0'*32]}).status_code==404
