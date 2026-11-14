"""Synthetic geospatial evidence only; never real sensor observations."""
import json
import math
import numpy as np
import pytest
import rasterio
from affine import Affine
from rasterio.transform import from_origin

from backend.app.schemas.alignment import ProductMetadata, TargetGrid, WarpLimits
from backend.app.schemas.raster import Code, Declaration
from backend.app.geospatial.validation import RasterError, inspect_raster
from backend.app.geospatial.sensor_adapters import adapt_sensor
from backend.app.geospatial.reprojection import reproject_raster, grid_from_bounds
from backend.app.geospatial.alignment import align_pair


@pytest.fixture
def make_raster(tmp_path):
    counter=0
    def make(data=None, *, transform=None, crs='EPSG:32643', modality='optical', bands=None,
             day='2025-01-01', nodata=None, mask=None, tags=None):
        nonlocal counter
        counter+=1
        path=tmp_path/f'synthetic_{counter}.tif'
        if data is None:data=np.arange(16,dtype='uint16').reshape(1,4,4)
        if data.ndim==2:data=data[None]
        with rasterio.open(path,'w',driver='GTiff',width=data.shape[2],height=data.shape[1],count=data.shape[0],dtype=data.dtype,
                           crs=crs,transform=transform or from_origin(500000,2000000,10,10),nodata=nodata) as dst:
            dst.write(data)
            for i,name in enumerate(bands or ['red']*data.shape[0],1):dst.set_band_description(i,name)
            meta={'ACQUISITION_DATE':day}
            if modality:meta['MODALITY']=modality
            dst.update_tags(**(meta | (tags or {})))
            if mask is not None:dst.write_mask(mask)
        return path
    return make


def grid_for(path):
    m=inspect_raster(path).metadata
    return TargetGrid(crs=m.crs,transform=m.transform,width=m.width,height=m.height)


def test_identity_warp_and_report(make_raster,tmp_path):
    source=make_raster(nodata=0)
    result=reproject_raster(source,tmp_path/'out.tif',grid_for(source))
    with rasterio.open(result.output_path) as dst:
        np.testing.assert_array_equal(dst.read(1),np.arange(16).reshape(4,4))
        assert dst.transform == from_origin(500000,2000000,10,10)
        assert dst.crs.to_epsg()==32643 and dst.nodata==0
        assert dst.descriptions==('red',)
        assert dst.read_masks(1)[0,0]==0
    assert result.invalid_pixels_per_band == [1]
    assert result.nodata_fraction_per_band == [1/16]
    assert not result.reprojection_occurred and not result.resampling_occurred
    assert result.grid_alignment_passed and not result.content_registration_evaluated
    assert json.loads(result.model_dump_json())['source']['width']==4


def test_no_nodata_valid_zero_and_outside_coverage(make_raster,tmp_path):
    source=make_raster()
    grid=grid_from_bounds('EPSG:32643',(499990,1999960,500040,2000000),(10,10))
    result=reproject_raster(source,tmp_path/'out.tif',grid)
    with rasterio.open(result.output_path) as dst:
        assert dst.nodata is None
        assert np.all(dst.read_masks(1)[:,0]==0)
        assert dst.read_masks(1)[0,1]==255 and dst.read(1)[0,1]==0
    assert result.invalid_pixels_per_band==[4]


def test_internal_mask_preserved(make_raster,tmp_path):
    mask=np.full((4,4),255,dtype='uint8');mask[1,2]=0
    source=make_raster(mask=mask)
    report=reproject_raster(source,tmp_path/'out.tif',grid_for(source))
    with rasterio.open(report.output_path) as dst:np.testing.assert_array_equal(dst.read_masks(1),mask)
    assert report.nodata_fraction_per_band==[1/16]


def test_nan_nodata(make_raster,tmp_path):
    data=np.ones((4,4),dtype='float32');data[0,0]=np.nan
    p=make_raster(data,nodata=np.nan)
    r=reproject_raster(p,tmp_path/'out.tif',grid_for(p))
    with rasterio.open(r.output_path) as dst:
        assert math.isnan(dst.nodata) and math.isnan(dst.read(1)[0,0])
        assert dst.read_masks(1)[0,0]==0
    assert r.invalid_pixels_per_band==[1]


def test_multiband(make_raster,tmp_path):
    data=np.stack([np.full((4,4),v,dtype='uint16') for v in [5,10,15]])
    p=make_raster(data,bands=['B02','B03','B04'],modality='multispectral')
    r=reproject_raster(p,tmp_path/'out.tif',grid_for(p))
    with rasterio.open(r.output_path) as dst:
        np.testing.assert_array_equal(dst.read(),data)
        assert dst.count==3 and dst.descriptions==('B02','B03','B04')


def test_per_band_nodata_conservative_mask(make_raster,tmp_path):
    data=np.full((2,4,4),7,dtype='uint16');data[0,1,1]=0
    p=make_raster(data,bands=['VV','VH'],modality='sar',nodata=0)
    r=reproject_raster(p,tmp_path/'out.tif',grid_for(p))
    with rasterio.open(r.output_path) as dst:assert np.all(dst.read_masks()[:,1,1]==0)
    assert r.invalid_pixels_per_band==[1,1]


def test_bilinear_independent_linear_plane(make_raster,tmp_path):
    data=np.array([[0,10],[20,30]],dtype='float32')
    p=make_raster(data,transform=from_origin(100,200,1,1))
    grid=TargetGrid(crs='EPSG:32643',transform=(1,0,100.5,0,-1,199.5),width=1,height=1)
    r=reproject_raster(p,tmp_path/'out.tif',grid,resampling='bilinear')
    with rasterio.open(r.output_path) as dst:assert dst.read(1)[0,0]==pytest.approx(15,abs=1e-5)
    assert r.resampling_occurred


def test_categorical_nearest(make_raster,tmp_path):
    p=make_raster(np.array([[1,2],[3,4]],dtype='uint8'),transform=from_origin(100,200,2,2))
    grid=grid_from_bounds('EPSG:32643',(100,196,104,200),(1,1))
    r=reproject_raster(p,tmp_path/'out.tif',grid,categorical=True)
    with rasterio.open(r.output_path) as dst:np.testing.assert_array_equal(dst.read(1),np.repeat(np.repeat([[1,2],[3,4]],2,0),2,1))


@pytest.mark.parametrize('method',['bilinear','cubic','average'])
def test_categorical_rejects_interpolation(make_raster,tmp_path,method):
    p=make_raster()
    with pytest.raises(RasterError):reproject_raster(p,tmp_path/'out.tif',grid_for(p),categorical=True,resampling=method)
    assert not (tmp_path/'out.tif').exists()


def test_different_crs_coordinates(make_raster,tmp_path):
    # Web Mercator x(1 degree) = R*pi/180, y(phi)=R*ln(tan(pi/4+phi/2)).
    radius=6378137
    x=radius*math.pi/180
    y=radius*math.log(math.tan(math.pi/4+math.radians(1)/2))
    p=make_raster(np.full((4,4),9,dtype='uint16'),crs='EPSG:4326',transform=from_origin(0,1,.25,.25))
    grid=grid_from_bounds('EPSG:3857',(0,0,x,y),(x/4,y/4))
    r=reproject_raster(p,tmp_path/'out.tif',grid)
    with rasterio.open(r.output_path) as dst:
        assert dst.bounds.right==pytest.approx(x,abs=1e-6)
        assert dst.bounds.top==pytest.approx(y,abs=1e-6)
        np.testing.assert_array_equal(dst.read(1),np.full((4,4),9))
    assert r.reprojection_occurred and r.resampling_occurred


@pytest.mark.parametrize('bounds,resolution', [((1,0,0,1),(1,1)),((0,1,1,0),(1,1)),((0,0,1,1),(0,1)),((0,0,float('inf'),1),(1,1))])
def test_invalid_extent(bounds,resolution):
    with pytest.raises(RasterError):grid_from_bounds('EPSG:32643',bounds,resolution)


@pytest.mark.parametrize('crs',['invalid','EPSG:999999','EPSG:4978'])
def test_invalid_crs(crs):
    with pytest.raises(RasterError):grid_from_bounds(crs,(0,0,10,10),(1,1))


@pytest.mark.parametrize('limits',[WarpLimits(max_dimension=2),WarpLimits(max_pixels=2),WarpLimits(max_output_bytes=1),WarpLimits(max_tile_bytes=1),WarpLimits(min_free_disk_bytes=10**18)])
def test_unsafe_output(make_raster,tmp_path,limits):
    p=make_raster()
    with pytest.raises(RasterError) as exc:reproject_raster(p,tmp_path/'out.tif',grid_for(p),limits=limits)
    assert exc.value.issue.code==Code.RESOURCE_LIMIT and not (tmp_path/'out.tif').exists()


def test_overwrite_prohibited(make_raster):
    p=make_raster();before=p.read_bytes()
    with pytest.raises(RasterError) as exc:reproject_raster(p,p,grid_for(p))
    assert exc.value.issue.code==Code.OUTPUT_EXISTS and p.read_bytes()==before


@pytest.mark.parametrize('workflow',['bitemporal','optical_sar'])
def test_aligned_pair(make_raster,tmp_path,workflow):
    a=make_raster()
    b=make_raster(day='2025-02-01',modality='sar' if workflow=='optical_sar' else 'optical',bands=['VV'] if workflow=='optical_sar' else ['red'])
    r=align_pair([a,b],[tmp_path/'a.tif',tmp_path/'b.tif'],workflow=workflow)
    assert r.target.width==4 and r.target.height==4 and r.grid_alignment_passed
    assert r.original_overlap_fraction==pytest.approx(1)
    assert r.original_crs_compatible and not r.content_registration_evaluated and not r.coregistration_verified


def test_partial_intersection_snaps_reference(make_raster,tmp_path):
    a=make_raster();b=make_raster(day='2025-02-01',transform=from_origin(500020,2000000,10,10))
    r=align_pair([a,b],[tmp_path/'a.tif',tmp_path/'b.tif'],workflow='bitemporal')
    assert (r.target.width,r.target.height)==(2,4)
    assert r.target.transform==(10,0,500020,0,-10,2000000)
    assert r.original_overlap_fraction==pytest.approx(.5)
    with rasterio.open(r.outputs[0].output_path) as dst:np.testing.assert_array_equal(dst.read(1),np.arange(16).reshape(4,4)[:,2:])


def test_resolution_and_reference_choice(make_raster,tmp_path):
    a=make_raster();b=make_raster(np.full((2,2),3,dtype='uint16'),day='2025-02-01',transform=from_origin(500000,2000000,20,20))
    r=align_pair([a,b],[tmp_path/'a.tif',tmp_path/'b.tif'],workflow='bitemporal',reference_index=1)
    assert r.target.width==2 and r.outputs[0].target_resolution==(20,20)
    assert r.outputs[0].resampling_occurred and not r.outputs[1].resampling_occurred


def test_pair_different_crs(make_raster,tmp_path):
    from pyproj import Transformer
    a=make_raster()
    t=Transformer.from_crs(32643,4326,always_xy=True)
    left,top=t.transform(500000,2000000);right,bottom=t.transform(500040,1999960)
    b=make_raster(day='2025-02-01',crs='EPSG:4326',transform=from_origin(left,top,(right-left)/4,(top-bottom)/4))
    r=align_pair([a,b],[tmp_path/'a.tif',tmp_path/'b.tif'],workflow='bitemporal')
    assert r.grid_alignment_passed and not r.original_crs_compatible and r.outputs[1].reprojection_occurred
    assert r.outputs[1].invalid_pixels_common_mask==0


def test_nonoverlap(make_raster,tmp_path):
    a=make_raster();b=make_raster(day='2025-02-01',transform=from_origin(600000,2000000,10,10))
    with pytest.raises(RasterError) as exc:align_pair([a,b],[tmp_path/'a.tif',tmp_path/'b.tif'],workflow='bitemporal')
    assert exc.value.issue.code==Code.NO_OVERLAP and not (tmp_path/'a.tif').exists()


def test_pair_failure_cleans_only_owned_outputs(make_raster,tmp_path):
    a=make_raster();b=make_raster(day='2025-02-01')
    with pytest.raises(RasterError):align_pair([a,b],[tmp_path/'a.tif',tmp_path/'b.tif'],workflow='bitemporal',categorical=(False,True),resampling=('nearest','bilinear'))
    assert not (tmp_path/'a.tif').exists() and not (tmp_path/'b.tif').exists() and a.exists() and b.exists()


@pytest.mark.parametrize('tags,modality,bands,adapter',[
    ({'PLATFORM':'Sentinel-1A','PRODUCT_TYPE':'GRD'},'sar',['VV'],'sentinel_1'),
    ({'SPACECRAFT_NAME':'Sentinel-2B','PROCESSING_LEVEL':'L2A'},'multispectral',['B04'],'sentinel_2'),
    ({},'optical',['red'],'generic_optical'), ({},'sar',['VV'],'generic_sar'), ({},None,['red'],'unknown')])
def test_adapters(make_raster,tags,modality,bands,adapter):
    p=make_raster(tags=tags,modality=modality,bands=bands)
    r=adapt_sensor(inspect_raster(p).metadata)
    assert r.adapter==adapter and r.fields['pixel_spacing'].value==[10,10]
    assert r.fields['crs'].source=='file_metadata'
    assert r.fields['sensor'].source=='unknown'
    if adapter=='sentinel_1':assert r.fields['polarizations'].value==['VV']
    json.loads(r.model_dump_json())


def test_product_and_user_provenance(make_raster):
    p=make_raster(modality=None,tags={'RADIOMETRIC_UNIT':'DN'})
    m=inspect_raster(p,declaration=Declaration(sensor='declared name',modality='optical',provenance='user note')).metadata
    r=adapt_sensor(m,ProductMetadata(platform='Sentinel-2A',sensor='MSI',bands=['B04'],product_type='L2A',provenance='verified product manifest'))
    assert r.adapter=='sentinel_2'
    assert r.fields['sensor'].source=='trusted_product_metadata' and r.fields['sensor'].value=='MSI'
    assert r.alternatives['sensor'][1].source=='user_declaration'
    assert any('Conflicting sensor' in w for w in r.warnings)
    assert r.fields['radiometry'].value=={'RADIOMETRIC_UNIT':'DN'}


def test_no_filename_sensor_guess(make_raster):
    p=make_raster();new=p.with_name('Sentinel-2A_RISAT_Cartosat.tif');p.rename(new)
    r=adapt_sensor(inspect_raster(new).metadata)
    assert r.adapter=='generic_optical' and r.fields['sensor'].value is None


def test_bad_product_band_count(make_raster):
    p=make_raster()
    with pytest.raises(RasterError):adapt_sensor(inspect_raster(p).metadata,ProductMetadata(bands=['B02','B03'],provenance='manifest'))


def test_bilinear_excludes_nodata(make_raster,tmp_path):
    p=make_raster(np.array([[0,10],[20,30]],dtype='float32'),nodata=0,transform=from_origin(100,200,1,1))
    grid=TargetGrid(crs='EPSG:32643',transform=(1,0,100.5,0,-1,199.5),width=1,height=1)
    r=reproject_raster(p,tmp_path/'out.tif',grid,resampling='bilinear')
    with rasterio.open(r.output_path) as dst:assert dst.read(1)[0,0]==pytest.approx(20,abs=1e-5)


def test_bilinear_excludes_internal_mask(make_raster,tmp_path):
    p=make_raster(np.array([[10000,10],[20,30]],dtype='float32'),mask=np.array([[0,255],[255,255]],dtype='uint8'),transform=from_origin(100,200,1,1))
    grid=TargetGrid(crs='EPSG:32643',transform=(1,0,100.5,0,-1,199.5),width=1,height=1)
    r=reproject_raster(p,tmp_path/'out.tif',grid,resampling='bilinear')
    with rasterio.open(r.output_path) as dst:assert dst.read(1)[0,0]==pytest.approx(20,abs=1e-5)


def test_rotated_reference_alignment(make_raster,tmp_path):
    t=Affine.translation(500000,2000000) @ Affine.rotation(20) @ Affine.scale(10,-10)
    a=make_raster(transform=t);b=make_raster(day='2025-02-01',transform=t @ Affine.translation(1,0))
    r=align_pair([a,b],[tmp_path/'a.tif',tmp_path/'b.tif'],workflow='bitemporal')
    assert (r.target.width,r.target.height)==(3,4)
    np.testing.assert_allclose(r.target.transform,tuple(t @ Affine.translation(1,0))[:6],atol=1e-7)
    assert r.grid_alignment_passed and r.original_overlap_fraction==pytest.approx(.75)


@pytest.mark.parametrize('coefficients',[(0,0,100,0,0,200),(float('nan'),0,100,0,-1,200)])
def test_invalid_affine(make_raster,tmp_path,coefficients):
    p=make_raster()
    grid=TargetGrid(crs='EPSG:32643',transform=coefficients,width=2,height=2)
    with pytest.raises(RasterError) as exc:reproject_raster(p,tmp_path/'out.tif',grid)
    assert exc.value.issue.code==Code.INVALID_TARGET


def test_metadata_radiometry_preserved_without_calibration(make_raster,tmp_path):
    p=make_raster(tags={'SENSOR':'MSI','PLATFORM':'Sentinel-2A','QUANTIFICATION_VALUE':'10000'})
    with rasterio.open(p,'r+') as src:
        src.scales=(.0001,);src.offsets=(-.1,);src.set_band_unit(1,'reflectance')
    sensor=adapt_sensor(inspect_raster(p).metadata)
    assert sensor.fields['radiometry'].value['QUANTIFICATION_VALUE']=='10000'
    r=reproject_raster(p,tmp_path/'out.tif',grid_for(p))
    with rasterio.open(r.output_path) as dst:
        assert dst.scales==(.0001,) and dst.offsets==(-.1,) and dst.units==('reflectance',)
        np.testing.assert_array_equal(dst.read(1),np.arange(16).reshape(4,4))


def test_sensor_extension_interface(make_raster):
    class ReviewedAdapter:
        name='test_extension_only'
        def matches(self,identity,modality):return identity=='TEST-PLATFORM'
        def check(self,fields):return ['Synthetic extension, not ISRO validation.']
    p=make_raster(tags={'PLATFORM':'TEST-PLATFORM'})
    r=adapt_sensor(inspect_raster(p).metadata,adapters=(ReviewedAdapter(),))
    assert r.adapter=='test_extension_only' and 'not ISRO' in r.warnings[0]


def test_empty_output_quality_measured(make_raster,tmp_path):
    p=make_raster(mask=np.zeros((4,4),dtype='uint8'))
    r=reproject_raster(p,tmp_path/'out.tif',grid_for(p))
    assert r.invalid_pixels_per_band==[16] and r.nodata_fraction_per_band==[1.0]
    assert not r.content_registration_evaluated


def test_complex_sar_rejected(make_raster,tmp_path):
    p=make_raster(np.ones((4,4),dtype='complex64'),modality='sar',bands=['VV'])
    with pytest.raises(RasterError) as exc:reproject_raster(p,tmp_path/'out.tif',grid_for(p))
    assert exc.value.issue.code==Code.INVALID_METADATA


def test_integer_continuous_avoids_rounding(make_raster,tmp_path):
    p=make_raster(np.array([[1,2],[3,4]],dtype='uint16'),transform=from_origin(100,200,1,1))
    grid=TargetGrid(crs='EPSG:32643',transform=(1,0,100.5,0,-1,199.5),width=1,height=1)
    r=reproject_raster(p,tmp_path/'out.tif',grid,resampling='bilinear')
    with rasterio.open(r.output_path) as dst:
        assert dst.dtypes==('float64',) and dst.read(1)[0,0]==pytest.approx(2.5)


def test_no_staging_left_after_success(make_raster,tmp_path):
    p=make_raster()
    reproject_raster(p,tmp_path/'out.tif',grid_for(p))
    assert not list(tmp_path.glob('.satquery-mask-*'))
