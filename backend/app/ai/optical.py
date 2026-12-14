"""Bounded, explicit optical display preparation for the two RGB-trained LoRAs."""
import numpy as np
from rasterio.enums import Resampling
from backend.app.pipeline.files import PipelineError
from backend.app.geospatial.validation import open_checked
from .preprocessing import PreparedArray


def rgb_mapping(metadata):
    if metadata.modality == 'sar':
        raise PipelineError('MODALITY_MISMATCH', 'SAR cannot be interpreted by an optical model.')
    names = [str(b.description or b.tags.get('BAND_NAME') or '').strip().lower() for b in metadata.bands]
    colors = [b.color for b in metadata.bands]
    tags = {k.upper():v for k,v in metadata.tags.items()}
    sensor = (tags.get('PLATFORM','')+' '+tags.get('SENSOR','')).lower()
    if any(n in ('vv','vh','hh','hv') for n in names) or any(s in sensor for s in ('sentinel-1','sentinel_1','risat')):
        raise PipelineError('MODALITY_MISMATCH','Radar sensor/polarization metadata is incompatible with optical RGB inference.')
    rgb=['red','green','blue']
    if all(names.count(n)==1 for n in rgb) and all(colors.count(n)==1 for n in rgb):
        if [names.index(n) for n in rgb]!=[colors.index(n) for n in rgb]:
            raise PipelineError('BAND_MISMATCH','Band names conflict with RGB color interpretation.')
    if ('sentinel-2' in sensor or 'sentinel_2' in sensor) and any(n in names for n in ('b04','b03','b02')):
        for name,color in zip(('b04','b03','b02'),rgb):
            if names.count(name)>1 or (color in colors and names[colors.index(color)] not in ('',name,color)):
                raise PipelineError('BAND_MISMATCH','Sentinel-2 identities conflict with display channel order.')
    for observed, required, source in ((names, ['red','green','blue'], 'band_names'),
                                        (colors, ['red','green','blue'], 'color_interpretation')):
        if all(observed.count(n)==1 for n in required):
            return [observed.index(n)+1 for n in required], source
    if ('sentinel-2' in sensor or 'sentinel_2' in sensor) and all(names.count(n)==1 for n in ['b04','b03','b02']):
        return [names.index(n)+1 for n in ['b04','b03','b02']], 'sentinel2_named_bands'
    raise PipelineError('BAND_MISMATCH', 'RGB identities are ambiguous. Supply embedded red/green/blue identities or verified Sentinel-2 band names; three bands alone do not prove RGB.')


def recipe_for(manifest, role):
    m = manifest.file_metadata
    indices, source = rgb_mapping(m)
    bands = [m.bands[i-1] for i in indices]
    if any(np.dtype(b.dtype).kind == 'c' for b in bands):
        raise PipelineError('COMPLEX_SAMPLES', 'Complex raster samples are not optical RGB.')
    if any(np.dtype(b.dtype).kind not in 'uif' for b in bands):
        raise PipelineError('OPTICAL_DTYPE', 'Unsupported optical sample type.')
    byte_rgb = all(b.dtype=='uint8' and b.scale==1 and b.offset==0 for b in bands)
    return {'image_id':manifest.image_id, 'sha256':manifest.sha256, 'role':role,
        'width':m.width,'height':m.height,'crs':m.crs if m.georeferenced else None,
        'transform':list(m.transform),'bands':['red','green','blue'],'band_indices':indices,
        'band_source':source,'modality':m.modality or 'optical_RGB_metadata',
        'acquisition_date':m.acquisition_date,'acquisition_date_source':m.date_source,
        'sensor':None,'sensor_source':None,'nodata_policy':'reject',
        'color_space_assumption':'RGB visualization; no sensor calibration inferred',
        'resize_applied':max(m.width,m.height)>512,'resampling_applied':max(m.width,m.height)>512,
        'resampling':'nearest; longest edge at most 512, aspect ratio preserved',
        'scaling':{'method':'uint8_div255' if byte_rgb else 'per_channel_percentile_2_98',
                   'scale':[b.scale for b in bands], 'offset':[b.offset for b in bands]},
        'content_registration_verified':False,
        'warnings':([] if byte_rgb else ['Percentile RGB is a display transform, not quantitative reflectance or verified training-domain parity.'])}


def read_optical(path, recipe, *, limits, registry=None):
    recipe = dict(recipe)
    with open_checked(path, limits, registry) as (src, _, __):
        ratio = min(1., 512/max(src.width,src.height))
        height, width = max(1,round(src.height*ratio)), max(1,round(src.width*ratio))
        if 3*height*width*24>limits.max_read_bytes:
            raise PipelineError('PREPROCESSING_BUDGET','Bounded RGB arrays exceed the configured read budget.')
        data = src.read(recipe['band_indices'], out_shape=(3,height,width), masked=True, resampling=Resampling.nearest)
    if np.iscomplexobj(data):
        raise PipelineError('COMPLEX_SAMPLES', 'Complex samples require a reviewed conversion.')
    valid = ~np.ma.getmaskarray(data) & np.isfinite(data.data)
    if not valid.all():
        raise PipelineError('INPUT_NODATA', 'Selected RGB view contains NoData/NaN pixels; choose a valid crop before inference.')
    values = data.data.astype('float32')
    if not np.isfinite(values).all():
        raise PipelineError('PREPROCESSING_VALUES','Samples cannot be represented safely as float32.')
    scaling = recipe['scaling']
    if scaling['method']=='uint8_div255':
        values /= 255
    else:
        bounds=[]
        for index in range(3):
            values[index] = values[index]*scaling['scale'][index]+scaling['offset'][index]
            lo,hi = np.percentile(values[index],[2,98])
            bounds.append([float(lo),float(hi)])
            values[index] = np.clip((values[index]-lo)/max(float(hi-lo),1e-12),0,1)
        recipe['display_percentiles']=bounds
    recipe['prepared_dimensions']=[width,height]
    return PreparedArray(values, valid, recipe)
