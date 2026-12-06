"""Real-weight API verification in isolated storage; synthetic temporal fixtures only.

This is a technical integration test, NOT CDVQA validation accuracy. Never modifies
the local operator's secrets, checkpoints or datasets. Run explicitly, outside pytest.
"""
import argparse
import hashlib
import json
from pathlib import Path
import secrets
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def make_application(root, optical, temporal, web_directory=None):
    from backend.app.api import create_app
    from backend.app.schemas.pipeline import Budgets
    from backend.app.schemas.models import ModelMetadata,RegistrationApproval
    from backend.app.ai.importer import import_model
    root=Path(root).absolute();root.mkdir(parents=True,exist_ok=False)
    token=secrets.token_urlsafe(32)
    app=create_app(root/'users',secrets.token_bytes(32),{hashlib.sha256(token.encode()).hexdigest():'operator'},
        web_directory=web_directory,budgets=Budgets(max_input_bytes=32*1024**2,memory_bytes=3*1024**3,timeout_seconds=300,concurrency=1))
    approval=RegistrationApproval(reviewed_by='local integration verification',
        reference='User-authorized private research on supplied trained adapters; base Apache-2.0 reviewed; no redistribution or scientific accuracy approval.',
        license_reviewed=True,trained_export_verified=True,execution_approved=True,adapter_runtime_verified=True)
    for folder in [optical,temporal]:
        folder=Path(folder).absolute()
        card=ModelMetadata.model_validate_json((folder/'metadata.json').read_text())
        status=import_model(app.state.service_for('operator').storage,folder/'resources',card,approval)
        if not status['available']:raise RuntimeError(status)
    return app,token


def fixtures(root, optical_source):
    import numpy as np
    import rasterio
    from rasterio.enums import ColorInterp
    from rasterio.transform import from_origin
    from PIL import Image
    root=Path(root)
    # Actual optical RGB sample, converted losslessly; no invented CRS/date.
    with Image.open(optical_source) as im:values=np.moveaxis(np.asarray(im.convert('RGB')),-1,0)
    with rasterio.open(root/'optical-smoke.tif','w',driver='GTiff',width=values.shape[2],height=values.shape[1],count=3,dtype='uint8',photometric='RGB') as dst:
        dst.write(values);dst.update_tags(MODALITY='optical',SOURCE='CDVQA training im1; optical runtime smoke only')
        for i,name in enumerate(['red','green','blue'],1):dst.set_band_description(i,name)
        dst.colorinterp=(ColorInterp.red,ColorInterp.green,ColorInterp.blue)
    for index in [0,1]:
        data=np.full((3,64,64),80,dtype='uint8')
        data[1,:,:]=130
        if index:data[:,16:40,16:40]=190
        with rasterio.open(root/f'synthetic-{index}.tif','w',driver='GTiff',width=64,height=64,count=3,dtype='uint8',
                transform=from_origin(500000,2000000,10,10),crs='EPSG:32643',photometric='RGB') as dst:
            dst.write(data);dst.update_tags(MODALITY='optical',ACQUISITION_DATE=f'2025-0{index+1}-01',SCOPE='SYNTHETIC TECHNICAL FIXTURE; NOT REAL GEOGRAPHY')
            for i,name in enumerate(['red','green','blue'],1):dst.set_band_description(i,name)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--optical',type=Path,required=True)
    p.add_argument('--temporal',type=Path,required=True)
    p.add_argument('--optical-image',type=Path,required=True)
    args=p.parse_args()
    from fastapi.testclient import TestClient
    app,token=make_application(args.root,args.optical,args.temporal)
    fixtures(args.root,args.optical_image)
    evidence={'scope':'Real weights, actual API; synthetic temporal fixtures, NOT scientific validation','analyses':[]}
    h={'Authorization':'Bearer '+token}
    with TestClient(app) as client:
        ids=[]
        for name in ['optical-smoke.tif','synthetic-0.tif','synthetic-1.tif']:
            response=client.post('/api/images',headers={**h,'X-Raster-Extension':'.tif','X-Raster-Name':name},content=(args.root/name).read_bytes())
            assert response.status_code==201,response.text
            ids.append(response.json()['image_id'])
        for task,images,question in [('vqa',ids[:1],'Is there vegetation in the image?'),
                                      ('vqa',ids[:1],'Describe this satellite image.'),
                                      ('change_vqa',ids[1:],'Have the areas of buildings changed in the first image?'),
                                      ('change_vqa',ids[1:],'What type of change is the largest?')]:
            plan=client.post('/api/plans',headers=h,json={'question':question,'task':task,'image_ids':images}).json()
            assert plan['status']=='ready',plan
            submitted=client.post('/api/plans/'+plan['plan_id']+'/submit',headers=h)
            assert submitted.status_code==201,submitted.text
            identity=submitted.json()['analysis_id']
            response=client.post('/api/analyses/'+identity+'/run',headers=h)
            trace=response.json();evidence['analyses'].append(trace)
            (args.root/'evidence.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
            assert response.status_code==200,response.text
            result=trace['steps'][0]['result']
            assert result['success'],result
            assert result['prediction']['prediction']['evidence_image_ids']==images
            report=client.get('/api/analyses/'+identity+'/report',headers=h)
            assert report.json()==trace
            print(json.dumps({'task':task,'question':question,'answer':result['prediction']['prediction']['answer'],
                              'analysis_id':identity,'report_verified':True}),flush=True)
        assert len(client.get('/api/images',headers=h).json())==3
    print('PASS: four actual inference jobs; repeated questions reused three uploads.',flush=True)


if __name__=='__main__':main()
