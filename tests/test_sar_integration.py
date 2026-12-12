"""Input, release and routing tests. No private fixtures or model substitutes."""
from types import SimpleNamespace
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from backend.app.ai.runtime import adapter_catalog
from backend.app.ai.sar import SARAdapter, composite, prepare_sar, inventory
from backend.app.ai.preprocessing import read_prepared
from backend.app.geospatial.validation import inspect_raster
from backend.app.pipeline.files import PipelineError
from backend.app.service import Query, classify


@pytest.fixture
def patch(tmp_path):
    path=tmp_path/'patch.tif'
    with rasterio.open(path,'w',driver='GTiff',count=2,width=64,height=64,dtype='float32',
            crs='EPSG:32610',transform=from_origin(500000,3000000,10,10),nodata=-9999) as ds:
        ds.write(np.stack([np.full((64,64),v,dtype='float32') for v in (-10,-20)]))
        ds.descriptions=('VV','VH')
        ds.update_tags(MODALITY='sar',PLATFORM='Sentinel-1',PRODUCT='EuroSAT-SAR',RADIOMETRIC_UNIT='dB')
    result=inspect_raster(path)
    assert result.valid
    return path,SimpleNamespace(file_metadata=result.metadata,image_id='1'*32,sha256='a'*64)


def test_db_preserved_and_mask_refused(patch):
    path,m=patch
    recipe=prepare_sar(m)
    assert recipe['bands']==['VV','VH'] and recipe['crs'] and not recipe['resize_applied']
    np.testing.assert_array_equal(read_prepared(path,recipe).values[:,0,0],[-10,-20])
    with rasterio.open(path,'r+') as ds:
        x=ds.read(1)
        x[0,0]=-9999
        ds.write(x,1)
    with pytest.raises(PipelineError,match='nodata'):
        read_prepared(path,recipe)


@pytest.mark.parametrize('field,value',[('width',65),('height',63),('count',1),('count',3),
    ('modality','optical'),('modality','multispectral'),('PLATFORM','unknown'),('PRODUCT','SLC'),
    ('RADIOMETRIC_UNIT','amplitude'),('RADIOMETRIC_UNIT','linear'),('description','VH'),
    ('description',None),('dtype','complex64'),('dtype','uint16'),('scale',0.1),('offset',1),('unit','m')])
def test_contract_rejects(patch,field,value):
    _,m=patch
    md=m.file_metadata
    if field.isupper():
        md.tags[field]=value
    elif field in ('width','height','count','modality'):
        m.file_metadata=md.model_copy(update={field:value})
    else:
        md.bands[0]=md.bands[0].model_copy(update={field:value})
    with pytest.raises(PipelineError):
        prepare_sar(m)


def test_training_difference_floor_round_and_clip():
    x=np.full((2,64,64),-20,dtype=np.float32)
    x[0,0,:2]=[-70,10]
    cfg=dict(low=[-40,-40,-10],high=[0,0,10],median=[0,0,2],floor_db=-70)
    np.testing.assert_array_equal(composite(x,cfg)[0,:3],[[0,128,153],[255,128,255],[128,128,128]])
    for invalid in (np.nan,np.inf,-np.inf):
        x[0,0,0]=invalid
        with pytest.raises(PipelineError):
            composite(x,cfg)


def test_gate_query_and_modified_inventory(tmp_path):
    for approved in (True,False):
        catalog=adapter_catalog(SimpleNamespace(adapter_runtime_verified=approved))
        assert (catalog.get('sar_lora_v1') is SARAdapter)==approved
    (tmp_path/'file_integrity_manifest.json').write_text('{}')
    with pytest.raises(PipelineError,match='manifest'):
        inventory(tmp_path)
    assert classify('Interpret SAR backscatter')[0]==['sar_interpretation']
    with pytest.raises(ValueError):
        Query(task='sar_interpretation',question=' ',image_ids=['1'*32])


def test_missing_image_and_empty_question():
    with pytest.raises(ValueError):
        Query(task='sar_interpretation',question='Is this a forest?',image_ids=[])
    with pytest.raises(ValueError):
        Query(task='sar_interpretation',image_ids=['1'*32])


def test_corrupt_and_all_nodata(patch,tmp_path):
    path,m=patch
    broken=tmp_path/'corrupt.tif'
    broken.write_bytes(path.read_bytes()[:10])
    assert not inspect_raster(broken).valid
    with rasterio.open(path,'r+') as ds:
        ds.write(np.full((2,64,64),-9999,dtype=np.float32))
    with pytest.raises(PipelineError):
        read_prepared(path,prepare_sar(m))


def test_missing_product_or_conflicting_polarization(patch):
    _,m=patch
    m.file_metadata.bands[1].tags['POLARIZATION']='VV'
    with pytest.raises(PipelineError,match='VV then VH'):
        prepare_sar(m)
    m.file_metadata.tags.pop('PRODUCT')
    with pytest.raises(PipelineError,match='EuroSAT'):
        prepare_sar(m)


@pytest.mark.parametrize('name',['base_model/model.safetensors','adapter/adapter_model.safetensors'])
def test_missing_weights_are_unavailable(name,tmp_path):
    from backend.app.ai.registry import inspect_artifacts
    with pytest.raises(PipelineError,match='missing'):
        inspect_artifacts(SimpleNamespace(files=[SimpleNamespace(path=name)]),tmp_path)


def test_gpu_refusal_and_cleanup(monkeypatch):
    import torch
    from backend.app.ai.runtime import invoke_adapter
    monkeypatch.setenv('SATQUERY_DEVICE','cuda')
    monkeypatch.setattr(torch.cuda,'is_available',lambda:False)
    adapter=SARAdapter()
    adapter.model=object()
    with pytest.raises(PipelineError,match='CUDA unavailable'):
        invoke_adapter(adapter,None,None,None,[],[],None,None)
    assert adapter.model is None
