"""Synthetic software checks, independent of private model access."""
from types import SimpleNamespace
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from backend.app.ai.fusion import prepare,confirm,pixels
from backend.app.geospatial.validation import inspect_raster
from backend.app.schemas.raster import Limits
from backend.app.pipeline.files import PipelineError
from backend.app.service import Query


def patch(root,role,plain=False,**options):
    path=root/(role+'.tif')
    args=dict(driver='GTiff',width=120,height=120,count=3 if role=='optical' else 2,dtype='uint8')
    if not plain:
        args.update(crs='EPSG:32643',transform=from_origin(500000,2100000,10,10))
    args.update(options)
    with rasterio.open(path,'w',**args) as dst:
        dst.write(np.full((dst.count,dst.height,dst.width),254,dtype=dst.dtypes[0]))
    return SimpleNamespace(file_metadata=inspect_raster(path).metadata,image_id=role,sha256=role)


@pytest.mark.parametrize('options',[
    dict(width=119),dict(height=121),dict(count=1),dict(dtype='uint16'),dict(crs='EPSG:32644'),
    dict(transform=from_origin(500001,2100000,10,10)),dict(nodata=254),dict(plain=True)])
def test_refuse_incompatible(tmp_path,options):
    pair=[patch(tmp_path,'optical'),patch(tmp_path,'sar',**options)]
    with pytest.raises(PipelineError):prepare(pair)


def test_order_and_plain(tmp_path):
    pair=[patch(tmp_path,r,plain=True) for r in ['optical','sar']]
    with pytest.raises(PipelineError):prepare(pair[::-1])
    recipes=prepare(pair)
    q=Query(image_ids=['a','b'],task='optical_sar',question='Forest?',fusion_task='binary')
    with pytest.raises(PipelineError):confirm(q,recipes)
    q.encoded_order_confirmed=True
    with pytest.raises(PipelineError):confirm(q,recipes)
    q.prealigned=True
    confirm(q,recipes)
    pair[1].file_metadata.bands[0].description='VH'
    with pytest.raises(PipelineError):prepare(pair)


def test_mean_and_mask(tmp_path):
    path=tmp_path/'sar.tif'
    patch(tmp_path,'sar',count=3)
    def read():
        return pixels(path,dict(role='sar'),Limits(),None)
    with rasterio.open(path,'r+') as dst:
        dst.write(np.full((120,120),255,dtype='uint8'),1)
    assert read()==bytes([255,254,254])*14400
    with rasterio.open(path,'r+') as dst:
        dst.write(np.zeros((120,120),dtype='uint8'),3)
    with pytest.raises(PipelineError,match='third'):read()
    with rasterio.open(path,'r+') as dst:dst.write_mask(False)
    with pytest.raises(PipelineError,match='valid'):read()


@pytest.mark.parametrize('task,text',[('binary',' '),('bad','forest?'),(None,'yes')])
def test_query(task,text):
    with pytest.raises(ValueError):
        Query(image_ids=['a','b'],task='optical_sar',question=text,fusion_task=task)


def test_corrupt(tmp_path):
    path=tmp_path/'broken.tif'
    path.write_bytes(b'II*\\x00')
    assert not inspect_raster(path).valid
