"""Synthetic software checks only; trained-weight runs have separate evidence."""
import hashlib
from datetime import datetime, timezone

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from PIL import Image

from backend.app.ai.change import (CDV1Adapter, mask_statistics, verify_change_artifacts,
    prepare_change_inputs, validate_card, MODEL_ID, ADAPTER_ID)
from backend.app.ai.preprocessing import PreparedArray, read_prepared
from backend.app.ai.runtime import adapter_catalog
from backend.app.geospatial.validation import inspect_raster
from backend.app.geospatial.sensor_adapters import adapt_sensor
from backend.app.pipeline.files import PipelineError
from backend.app.schemas.models import ModelMetadata, RegistrationApproval, InferenceRequest
from backend.app.schemas.pipeline import InputManifest
from backend.app.service import Query


@pytest.fixture
def change_card():
    spec={'representation':'rgb','modality':'optical','bands':['red','green','blue'],
        'band_indices':[1,2,3],'max_width':512,'max_height':512,'exact_width':512,'exact_height':512,
        'require_crs':True,'color_space':'sensor_rgb','nodata_policy':'mask','resolution_notes':'synthetic test',
        'scaling':{'version':'1.0.0','scale':[1/255]*3,'offset':[0]*3,'mean':[0]*3,'std':[1]*3,'provenance':'test'}}
    return ModelMetadata(model_id=MODEL_ID,version='1.0.0',adapter_id=ADAPTER_ID,artifact_kind='software_test_fixture',
        tasks=['change_detection'],change_classes=[0,1],inputs=[dict(spec,role=r) for r in ['before','after']],
        preprocessing_version='1.0.0',output_schema='satquery.prediction.v1',
        files=[{'path':n,'role':r,'format':f,'sha256':'0'*64,'bytes':1} for n,r,f in
            [('model.safetensors','weights','safetensors'),('source_audit.json','config','json')]],
        provenance={'source':'test','license':'test','license_reference':'test','dataset_split_reference':'test',
            'split_manifest_sha256':'0'*64,'metrics_scope':'software_fixture'},
        runtime={'device':'cpu','memory_bytes':1024**3,'dependencies':{},'notes':'test'})


def make_pair(tmp_path, *, width=512, dtype='uint8', nodata=False):
    result=[]
    for i in range(2):
        path=tmp_path/f'fixture-{i}.tif'
        values=np.full((3,512,width),128,dtype=dtype)
        if nodata:values[:,:10,:]=0
        with rasterio.open(path,'w',driver='GTiff',width=width,height=512,count=3,dtype=dtype,
                crs='EPSG:32643',transform=from_origin(500000,2000000,10,10),nodata=0 if nodata else None) as dst:
            dst.write(values)
            for j,name in enumerate(['red','green','blue'],1):dst.set_band_description(j,name)
            dst.update_tags(MODALITY='optical',ACQUISITION_DATE=f'2020-01-0{i+1}')
        v=inspect_raster(path);assert v.valid
        manifest=InputManifest(image_id=f'{i+1:032x}',original_filename_untrusted=path.name,relative_path=path.name,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),file_bytes=path.stat().st_size,staged_at=datetime.now(timezone.utc),
            file_metadata=v.metadata,sensor=adapt_sensor(v.metadata),unknown_fields=[],validation={})
        result.append((path,manifest))
    return result


def test_native_preprocessing_mask_and_scale(tmp_path,change_card):
    pair=make_pair(tmp_path,nodata=True)
    recipes=prepare_change_inputs(change_card,[m for _,m in pair])
    a=read_prepared(pair[0][0],recipes[0])
    assert a.values.shape==(3,512,512) and not recipes[0]['resize_applied']
    assert not a.valid_mask[:,:10].any() and a.valid_mask[:,10:].all()
    assert np.all(a.values[:,:10]==0)
    np.testing.assert_array_equal(a.values[:,10:],np.full((3,502,512),128,dtype='float32')/255)


@pytest.mark.parametrize('kwargs,code',[({'width':513},'INPUT_DIMENSIONS'),({'dtype':'uint16'},'OPTICAL_DTYPE')])
def test_unsupported_native_inputs(tmp_path,change_card,kwargs,code):
    pair=make_pair(tmp_path,**kwargs)
    with pytest.raises(PipelineError) as e:prepare_change_inputs(change_card,[m for _,m in pair])
    assert e.value.code==code


def test_reversed_dates_rejected(tmp_path,change_card):
    pair=make_pair(tmp_path)
    with pytest.raises(PipelineError) as e:prepare_change_inputs(change_card,[m for _,m in pair][::-1])
    assert e.value.code=='PAIR_INCOMPATIBLE'


def test_statistics_exclude_invalid():
    result=mask_statistics(np.array([[0,1],[255,1]],dtype='uint8'))
    assert result['valid_pixels']==3 and result['changed_pixels']==2 and result['unchanged_pixels']==1
    assert result['invalid_pixels']==1 and result['changed_percentage']==pytest.approx(200/3)
    assert result['physical_area'] is None


@pytest.mark.parametrize('mask',[np.full((2,2),255,dtype='uint8'),np.array([[2]],dtype='uint8'),np.zeros((2,2),dtype='float32')])
def test_invalid_masks_refused(mask):
    with pytest.raises(PipelineError):mask_statistics(mask)


def test_exports_and_tampered_display(tmp_path,change_card):
    pair=make_pair(tmp_path,nodata=True)
    recipes=prepare_change_inputs(change_card,[m for _,m in pair])
    inputs=[read_prepared(p,r) for (p,_),r in zip(pair,recipes)]
    adapter=CDV1Adapter();adapter.mask=np.zeros((512,512),dtype='uint8')
    adapter.mask[:10]=255;adapter.mask[10:20]=1
    adapter.statistics=mask_statistics(adapter.mask);adapter.mask_id='a'*32;adapter.environment={'inference_seconds':'0.01'}
    out=tmp_path/'output';out.mkdir()
    artifacts,verified,report=adapter.write_artifacts(out,inputs,16*1024**2)
    assert len(artifacts)==3 and verified['a'*32]['observed_classes']==[0,1]
    assert report['statistics']['changed_pixels']==5120
    with rasterio.open(out/'change-mask.tif') as src:
        assert src.nodata==255 and src.crs.to_epsg()==32643
        np.testing.assert_array_equal(src.read(1),adapter.mask)
    with Image.open(out/'change-mask.png') as im:a=np.array(im)
    a[30,30,:3]=[255,80,0];Image.fromarray(a).save(out/'change-mask.png')
    with pytest.raises(PipelineError,match='PNG prediction differs'):verify_change_artifacts(out,'a'*32,recipes[0],16*1024**2)


def test_zero_valid_pair_never_executes_model():
    adapter=CDV1Adapter()
    a=PreparedArray(np.zeros((3,512,512),dtype='float32'),np.zeros((3,512,512),dtype=bool),{})
    request=InferenceRequest(model_id=MODEL_ID,model_version='1.0.0',task='change_detection',preprocessing_version='1.0.0')
    with pytest.raises(PipelineError) as e:adapter.infer(request,[a,a])
    assert e.value.code=='INPUT_NODATA'


def test_questionless_segmentation_and_runtime_gate(change_card):
    assert Query(task='change_detection',image_ids=['a'*32,'b'*32]).question is None
    with pytest.raises(ValueError):Query(task='vqa',image_ids=['a'*32])
    approval=RegistrationApproval(reviewed_by='test',reference='test')
    assert ADAPTER_ID not in adapter_catalog(approval)
    assert ADAPTER_ID in adapter_catalog(approval.model_copy(update={'adapter_runtime_verified':True}))
    with pytest.raises(PipelineError):validate_card(change_card.model_copy(update={'model_id':'wrong_model'}))


@pytest.mark.parametrize('width',[511,513,801,896,897])
def test_bounded_tiling_opt_in(monkeypatch,tmp_path,change_card,width):
    monkeypatch.setenv('SATQUERY_CD_TILING','1')
    pair=make_pair(tmp_path,width=width,nodata=True)
    manifests=[m for _,m in pair]
    if width<512 or width>896:
        with pytest.raises(PipelineError,match='896'):
            prepare_change_inputs(change_card,manifests)
        return
    recipes=prepare_change_inputs(change_card,manifests)
    assert recipes[0]['width']==width and recipes[1]['tiling']['blend']=='mean logits'
    a=read_prepared(pair[0][0],recipes[0])
    assert a.values.shape==(3,512,width) and not a.valid_mask[:,:10].any()
