from test_application import application,raster_bytes,upload
import hashlib
import pytest

def test_owned_history_overview_and_source_download(application,raster_bytes):
 app,client,h=application
 image=upload(client,h[0],raster_bytes)
 assert client.get('/api/overview',headers=h[0]).json()['assets']==1
 assert client.get('/api/overview',headers=h[1]).json()['assets']==0
 assert client.get('/api/images/'+image+'/download',headers=h[1]).status_code==404
 response=client.get('/api/images/'+image+'/download',headers=h[0])
 assert response.status_code==200 and response.content==raster_bytes
 p=client.post('/api/plans',headers=h[0],json={'question':'Inspect metadata','image_ids':[image]}).json()
 a=client.post('/api/plans/'+p['plan_id']+'/submit',headers=h[0]).json()
 records=client.get('/api/analyses?limit=1',headers=h[0]).json()
 assert records['total']==1 and records['items'][0]['analysis_id']==a['analysis_id']
 assert records['items'][0]['states']==['queued']
 assert client.get('/api/analyses',headers=h[1]).json()['total']==0
 assert client.get('/api/analyses?offset=1',headers=h[0]).json()['items']==[]
 assert client.get('/api/analyses?limit=101',headers=h[0]).status_code==422
 assert client.get('/api/overview',headers=h[0]).json()['jobs']['queued']==1

@pytest.mark.parametrize('path',['/api/overview','/api/analyses','/api/images/'+'0'*32+'/download'])
def test_catalog_authentication(application,path):
 assert application[1].get(path).status_code==401

def test_pair_endpoint_uses_owned_validated_inputs(application,raster_bytes):
 app,client,h=application
 image=upload(client,h[0],raster_bytes)
 body={'operation':'align','image_ids':[image,image],'workflow':'bitemporal'}
 assert client.post('/api/pairs/validate',headers=h[1],json=body).status_code==404
 result=client.post('/api/pairs/validate',headers=h[0],json=body)
 assert result.status_code==200 and result.json()['status']!='compatible'
 assert client.post('/api/pairs/validate',headers=h[0],json={'operation':'inspect','image_ids':[image]}).status_code==422

def test_evaluation_recomputes_supplied_predictions_with_honest_provenance(application):
 from test_continuation import manifest
 app,client,h=application
 body={'manifest':manifest(),'predictions':{'model_sha256':'2'*64,'processor_revision':'fixture','preprocessing_version':'1.0.0','scope':'software_fixture','predictions':{'b':'no'}},'split':'test'}
 assert client.post('/api/evaluations/score',json=body).status_code==401
 response=client.post('/api/evaluations/score',headers=h[0],json=body)
 assert response.status_code==200
 report=response.json()
 assert report['samples']==1 and report['accuracy']==1 and report['inference_reproduced'] is False
 assert report['provenance']=='user_supplied_predictions'
 body['manifest']['samples'][1]['group']='a'
 assert client.post('/api/evaluations/score',headers=h[0],json=body).status_code==422
