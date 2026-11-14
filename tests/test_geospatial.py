"""Tiny generated fixtures are synthetic, never satellite observations."""
import hashlib
import json
from pathlib import Path
import warnings

import numpy as np
import pytest
import rasterio
from affine import Affine
from rasterio.transform import from_origin
from rasterio.windows import Window
from rasterio.errors import NotGeoreferencedWarning

from backend.app.geospatial.validation import BenchmarkRegistry, RasterError, check_dimensions, inspect_raster
from backend.app.geospatial.raster_reader import read_window
from backend.app.geospatial.band_utils import select_named_bands
from backend.app.geospatial.pair_validator import validate_pair
from backend.app.schemas.raster import Code, Declaration, Limits, PairStatus


@pytest.fixture
def raster(tmp_path):
    counter = 0
    def create(*, modality='optical', bands=('red','green','blue'), crs='EPSG:32643',
               transform=None, day='2025-01-01', nodata=0, mask=False, driver='GTiff',
               tags=None, dtype='uint16', width=8, height=6):
        nonlocal counter
        counter += 1
        path = tmp_path / f'synthetic_{counter}.{dict(GTiff="tif", PNG="png", JPEG="jpg")[driver]}'
        data = np.arange(len(bands)*width*height, dtype=dtype).reshape(len(bands), height, width)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', NotGeoreferencedWarning)
            with rasterio.open(path, 'w', driver=driver, width=width, height=height, count=len(bands),
                               dtype=dtype, crs=crs, transform=transform if transform is not None else from_origin(500000,2000000,10,10), nodata=nodata) as dst:
                dst.write(data)
                for i, name in enumerate(bands, 1):
                    if name:
                        dst.set_band_description(i, name)
                meta = {'SENSOR':'SYNTHETIC_TEST_ONLY'}
                if modality:
                    meta['MODALITY'] = modality
                if day:
                    meta['ACQUISITION_DATE'] = day
                dst.update_tags(**(meta | (tags or {})))
                if mask:
                    valid = np.full((height,width),255,dtype='uint8'); valid[1,1]=0
                    dst.write_mask(valid)
        return path, data
    return create


def codes(result):
    return {i.code for i in result.issues}


def pair(raster, **second):
    a,_ = raster()
    b,_ = raster(modality='sar', bands=('VV','VH'), **second)
    return [inspect_raster(a), inspect_raster(b)]


def test_metadata(raster):
    path, data = raster()
    result = inspect_raster(path, require_crs=True, require_modality=True)
    assert result.valid
    m = result.metadata
    assert (m.filename,m.driver,m.width,m.height,m.count) == (path.name,'GTiff',8,6,3)
    assert m.epsg == 32643 and m.crs and m.georeferenced
    assert m.bounds == (500000,1999940,500080,2000000)
    assert m.resolution == (10,10)
    assert m.transform == (10,0,500000,0,-10,2000000)
    assert m.bands[0].dtype == str(data.dtype) and m.bands[0].nodata == 0
    assert m.modality_source == 'raster_tag' and m.sensor_tags['SENSOR'] == 'SYNTHETIC_TEST_ONLY'
    assert m.acquisition_date == '2025-01-01'
    assert json.loads(m.model_dump_json())['epsg'] == 32643


@pytest.mark.parametrize('modality,bands', [('optical',('pan',)),('multispectral',('B02','B03','B04','B08')),('sar',('VV','VH'))])
def test_modalities_and_native_samples(raster, modality, bands):
    path,data = raster(modality=modality,bands=bands)
    assert inspect_raster(path).metadata.modality == modality
    chunk = read_window(path,window=Window(0,0,8,6))
    np.testing.assert_array_equal(chunk.data, data)
    assert chunk.data.dtype == data.dtype


def test_window_selected_bands(raster):
    path,data=raster()
    chunk=read_window(path,window=Window(2,1,3,2),bands=[3,1])
    np.testing.assert_array_equal(chunk.data, data[[2,0],1:3,2:5])
    assert chunk.transform == (10,0,500020,0,-10,1999990)
    assert chunk.validity['pixels_per_band'] == 6


def test_nodata(raster):
    path,_=raster()
    chunk=read_window(path,window=Window(0,0,8,6),bands=[1])
    assert chunk.data[0,0,0] == 0 and chunk.masks[0,0,0] == 0
    assert chunk.masked.mask[0,0,0] and chunk.validity['valid_pixels_per_band'] == [47]


def test_internal_mask(raster):
    path,_=raster(mask=True,nodata=None)
    chunk=read_window(path,window=Window(0,0,8,6),bands=[1])
    assert chunk.masks[0,1,1] == 0 and chunk.masks[0,0,0] == 255


@pytest.mark.parametrize('indices', [[],[0],[4],[1,1],[True],[1.2]])
def test_bad_bands(raster, indices):
    path,_=raster()
    with pytest.raises(RasterError) as exc:
        read_window(path,window=Window(0,0,1,1),bands=indices)
    assert exc.value.issue.code == Code.INVALID_BANDS


@pytest.mark.parametrize('window', [None,Window(-1,0,1,1),Window(0,0,0,1),Window(0,0,9,1),Window(.5,0,1,1)])
def test_bad_windows(raster,window):
    path,_=raster()
    with pytest.raises(RasterError) as exc:
        read_window(path,window=window)
    assert exc.value.issue.code == Code.INVALID_WINDOW


def test_named_band_selection(raster):
    path,_=raster(modality='sar',bands=('VV','VH'))
    m=inspect_raster(path).metadata
    assert select_named_bands(m,['vh','vv'],modality='sar') == [2,1]
    for names in ([],['HH'],['VV','VV']):
        with pytest.raises(RasterError):select_named_bands(m,names)
    with pytest.raises(RasterError):select_named_bands(m,['VV'],modality='optical')


def test_unreferenced_tiff(raster):
    path,_=raster(crs=None,transform=Affine.identity(),modality=None,day=None)
    result=inspect_raster(path)
    assert result.valid and not result.metadata.georeferenced and result.metadata.epsg is None
    assert {Code.MISSING_CRS,Code.MISSING_MODALITY} <= codes(result)
    assert not inspect_raster(path,require_crs=True).valid
    assert not inspect_raster(path,require_modality=True).valid


def test_declarations_and_conflicts(raster):
    path,_=raster(modality=None,bands=(None,),day=None)
    declaration=Declaration(modality='sar',bands=['VV'],sensor='user sensor',provenance='reviewed sidecar',acquisition_date='2025-01-01',date_verified=True)
    result=inspect_raster(path,declaration=declaration)
    assert result.valid and result.metadata.modality_source == 'user_declaration'
    assert result.metadata.raster_modality is None and result.metadata.declaration == declaration
    assert result.metadata.date_source == 'verified_user_declaration:reviewed sidecar'
    path,_=raster()
    assert Code.METADATA_CONFLICT in codes(inspect_raster(path,declaration=declaration))


def test_missing_corrupt_and_wrong_format(tmp_path):
    assert Code.FILE_NOT_FOUND in codes(inspect_raster(tmp_path/'missing.tif'))
    for content in (b'junk', b'II*\x00broken'):
        p=tmp_path/'corrupt.tif';p.write_bytes(content)
        assert Code.CORRUPT_RASTER in codes(inspect_raster(p))
    p=tmp_path/'image.txt';p.write_text('test')
    assert Code.UNSUPPORTED_FORMAT in codes(inspect_raster(p))


@pytest.mark.parametrize('limit', [Limits(max_file_bytes=1),Limits(max_dimension=2),Limits(max_pixels=10),Limits(max_bands=1),Limits(max_block_bytes=1)])
def test_resource_limits(raster,limit):
    path,_=raster()
    assert Code.RESOURCE_LIMIT in codes(inspect_raster(path,limits=limit))


def test_read_budget_and_zero_dimensions(raster):
    path,_=raster()
    with pytest.raises(RasterError) as exc:read_window(path,window=Window(0,0,8,6),limits=Limits(max_read_bytes=1))
    assert exc.value.issue.code == Code.RESOURCE_LIMIT
    for dimensions in [(0,1,1),(1,0,1),(1,1,0)]:
        with pytest.raises(RasterError):check_dimensions(*dimensions,Limits())


@pytest.mark.parametrize('driver',['PNG','JPEG'])
def test_benchmark_allowlist(raster,driver):
    path,_=raster(driver=driver,bands=('gray',),dtype='uint8',crs=None,transform=Affine.identity(),nodata=None)
    assert Code.BENCHMARK_NOT_APPROVED in codes(inspect_raster(path))
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    registry=BenchmarkRegistry({digest:'synthetic-unit-test-only'})
    result=inspect_raster(path,registry=registry)
    assert result.valid and result.metadata.benchmark_id == 'synthetic-unit-test-only'
    chunk=read_window(path,window=Window(0,0,2,2),registry=registry)
    assert chunk.data.shape == (1,2,2)
    assert not inspect_raster(path,registry=BenchmarkRegistry({'0'*64:'claimed VRSBench'})).valid
    with pytest.raises(TypeError):registry.entries[digest]='changed'
    renamed=path.with_suffix('.tif');renamed.write_bytes(path.read_bytes())
    assert not inspect_raster(renamed).valid


def test_joint_aligned(raster):
    result=validate_pair(pair(raster),workflow='optical_sar')
    assert result.status == PairStatus.COMPATIBLE and result.grid_aligned
    assert result.overlap_fraction == pytest.approx(1) and not result.coregistration_verified
    json.loads(result.model_dump_json())


@pytest.mark.parametrize('transform', [from_origin(500005,2000000,10,10),from_origin(500000,2000000,20,20)])
def test_misaligned_pair(raster,transform):
    result=validate_pair(pair(raster,transform=transform),workflow='optical_sar',min_overlap=.2)
    assert result.status == PairStatus.PREPROCESSING and not result.grid_aligned


def test_no_overlap(raster):
    result=validate_pair(pair(raster,transform=from_origin(600000,2000000,10,10)),workflow='optical_sar')
    assert result.status == PairStatus.INCOMPATIBLE and Code.NO_OVERLAP in codes(result)


def test_pair_count_and_wrong_modality(raster):
    p,_=raster();m=inspect_raster(p)
    for images in ([],[m],[m,m,m]):
        assert Code.PAIR_COUNT in codes(validate_pair(images,workflow='optical_sar'))
    assert Code.MODALITY_MISMATCH in codes(validate_pair([m,m],workflow='optical_sar'))


@pytest.mark.parametrize('kwargs,code',[({'crs':None},Code.MISSING_CRS),({'bands':(None,None)},Code.MISSING_BANDS),({'modality':None},Code.MISSING_MODALITY)])
def test_pair_missing_metadata(raster,kwargs,code):
    a,_=raster();b,_=raster(**kwargs)
    result=validate_pair([inspect_raster(a),inspect_raster(b)],workflow='optical_sar')
    assert result.status == PairStatus.MISSING and code in codes(result)


def test_different_crs(raster):
    from pyproj import Transformer
    a,_=raster()
    project=Transformer.from_crs(32643,4326,always_xy=True)
    left,top=project.transform(500000,2000000);right,bottom=project.transform(500080,1999940)
    b,_=raster(modality='sar',bands=('VV',),crs='EPSG:4326',transform=from_origin(left,top,(right-left)/8,(top-bottom)/6))
    result=validate_pair([inspect_raster(a),inspect_raster(b)],workflow='optical_sar',min_overlap=.8)
    assert result.status == PairStatus.PREPROCESSING and Code.REPROJECTION_REQUIRED in codes(result)


@pytest.mark.parametrize('day,status,code', [('2025-02-01',PairStatus.COMPATIBLE,None),('2025-01-01',PairStatus.INCOMPATIBLE,Code.DATE_ORDER),('2024-12-01',PairStatus.INCOMPATIBLE,Code.DATE_ORDER),(None,PairStatus.MISSING,Code.MISSING_DATE),('bad-date',PairStatus.MISSING,Code.MISSING_DATE)])
def test_temporal_dates(raster,day,status,code):
    a,_=raster();b,_=raster(day=day)
    result=validate_pair([inspect_raster(a),inspect_raster(b)],workflow='bitemporal')
    assert result.status == status
    if code:assert code in codes(result)


def test_temporal_user_dates(raster):
    a,_=raster(day=None);b,_=raster(day=None)
    def read(path,day,verified):
        return inspect_raster(path,declaration=Declaration(acquisition_date=day,date_verified=verified,provenance='operator inspected signed manifest'))
    assert validate_pair([read(a,'2025-01-01',True),read(b,'2025-02-01',True)],workflow='bitemporal').status == PairStatus.COMPATIBLE
    assert validate_pair([read(a,'2025-01-01',False),read(b,'2025-02-01',True)],workflow='bitemporal').status == PairStatus.MISSING


def test_temporal_bands_and_provenance_conflicts(raster):
    a,_=raster();b,_=raster(day='2025-02-01',bands=('blue','green','red'))
    assert Code.INVALID_BANDS in codes(validate_pair([inspect_raster(a),inspect_raster(b)],workflow='bitemporal'))
    result=inspect_raster(a,declaration=Declaration(provenance='test',acquisition_date='2025-03-01',date_verified=True))
    assert not result.valid and Code.METADATA_CONFLICT in codes(result)


def test_nonfinite_nodata_json(raster):
    path,_=raster(dtype='float32',nodata=float('nan'))
    assert inspect_raster(path).metadata.bands[0].nodata == 'nan'
    json.loads(inspect_raster(path).model_dump_json())


def test_rotated_footprints_not_bounding_boxes(raster):
    transform = Affine.translation(500000,2000000) @ Affine.rotation(45) @ Affine.scale(10,-10)
    a,_=raster(transform=transform)
    b,_=raster(modality='sar',bands=('VV',),transform=transform @ Affine.translation(9,0))
    ma,mb=inspect_raster(a),inspect_raster(b)
    assert min(ma.metadata.bounds[2],mb.metadata.bounds[2]) > max(ma.metadata.bounds[0],mb.metadata.bounds[0])
    result=validate_pair([ma,mb],workflow='optical_sar')
    assert result.status == PairStatus.INCOMPATIBLE and result.overlap_fraction == pytest.approx(0)


def test_rotated_aligned_pair(raster):
    t=Affine.translation(500000,2000000) @ Affine.rotation(20) @ Affine.scale(10,-10)
    a,_=raster(transform=t);b,_=raster(transform=t,day='2025-02-01')
    assert validate_pair([inspect_raster(a),inspect_raster(b)],workflow='bitemporal').status == PairStatus.COMPATIBLE


@pytest.mark.parametrize('date_value', ['2025-02-30','2025-01-02T12:00:00'])
def test_invalid_declared_dates(raster,date_value):
    path,_=raster(day=None)
    r=inspect_raster(path,declaration=Declaration(provenance='test',date_verified=True,acquisition_date=date_value))
    assert not r.valid and Code.INVALID_DATE in codes(r)


def test_timezone_order_and_precision(raster):
    a,_=raster(day='2025-01-01T10:00:00+05:30')
    b,_=raster(day='2025-01-01T05:00:00Z')
    assert validate_pair([inspect_raster(a),inspect_raster(b)],workflow='bitemporal').status == PairStatus.COMPATIBLE
    c,_=raster(day='2025-01-02')
    assert validate_pair([inspect_raster(a),inspect_raster(c)],workflow='bitemporal').status == PairStatus.MISSING


def test_conflicting_embedded_dates(raster):
    p,_=raster(tags={'SENSING_TIME':'2025-02-01'})
    assert Code.METADATA_CONFLICT in codes(inspect_raster(p))


def test_ambiguous_band_names(raster):
    p,_=raster(bands=('VV','VV'),modality='sar')
    with pytest.raises(RasterError):select_named_bands(inspect_raster(p).metadata,['VV'])
    a,_=raster()
    assert Code.INVALID_BANDS in codes(validate_pair([inspect_raster(a),inspect_raster(p)],workflow='optical_sar'))


def test_truncated_pixel_payload(raster):
    import struct
    p,_=raster()
    content=p.read_bytes()
    endian = '<' if content[:2] == b'II' else '>'
    ifd = struct.unpack_from(endian+'I',content,4)[0]
    count = struct.unpack_from(endian+'H',content,ifd)[0]
    entries = [struct.unpack_from(endian+'HHII',content,ifd+2+12*i) for i in range(count)]
    _,kind,n,value = next(entry for entry in entries if entry[0] == 273)
    offset = value if n == 1 else struct.unpack_from(endian+('I' if kind == 4 else 'H'),content,value)[0]
    p.write_bytes(content[:offset+10])
    assert not inspect_raster(p).valid


def test_sparse_large_raster_small_window(tmp_path):
    path=tmp_path/'synthetic_sparse.tif'
    with rasterio.open(path,'w',driver='GTiff',width=4096,height=4096,count=1,dtype='uint16',
                       tiled=True,blockxsize=16,blockysize=16,sparse_ok=True,
                       crs='EPSG:32643',transform=from_origin(500000,2000000,10,10)) as dst:
        dst.write(np.full((1,2,2),42,dtype='uint16'),window=Window(0,0,2,2))
    chunk=read_window(path,window=Window(0,0,2,2),limits=Limits(max_read_bytes=32))
    assert chunk.data.shape == (1,2,2) and np.all(chunk.data == 42)
    with pytest.raises(RasterError):read_window(path,window=Window(0,0,4096,4096),limits=Limits(max_read_bytes=32))


def test_result_json_includes_valid(raster):
    p,_=raster()
    assert json.loads(inspect_raster(p).model_dump_json())['valid'] is True
