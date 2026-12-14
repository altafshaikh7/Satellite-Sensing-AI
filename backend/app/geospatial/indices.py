"""Deterministic NDVI summary; explicit surface-reflectance observations required."""
import numpy as np
from rasterio.windows import Window
from backend.app.pipeline.files import PipelineError
from .validation import inspect_raster
from .raster_reader import read_window


def validate_ndvi(metadata,kind="ndvi"):
    if kind not in ("ndvi","ndwi"):raise ValueError("Unsupported normalized index.")
    visible="B04" if kind=="ndvi" else "B03"
    if any(np.dtype(b.dtype).kind=='c' for b in metadata.bands):
        raise PipelineError('COMPLEX_SAMPLES','Reflectance indices require real samples; complex-to-power conversion is not implicit.')
    tags={k.upper():v for k,v in metadata.tags.items()}
    names=[]
    for band in metadata.bands:
        labels={value.strip().upper() for value in (band.description,band.tags.get('BAND_NAME')) if value}
        if len(labels)>1 and labels.intersection({visible,'B08'}):
            raise PipelineError(kind.upper()+'_BANDS','Conflicting spectral band identities.')
        names.append(next(iter(labels)) if len(labels)==1 else None)
    if metadata.modality!='multispectral' or names.count(visible)!=1 or names.count('B08')!=1:
        raise PipelineError(kind.upper()+'_BANDS',f'{kind.upper()} requires uniquely identified Sentinel-2 {visible} and B08 bands on the same grid.')
    if tags.get('RADIOMETRIC_UNIT')!='surface_reflectance' or not tags.get('CALIBRATION_REFERENCE','').strip():
        raise PipelineError(kind.upper()+'_CALIBRATION','Observed surface-reflectance units and a calibration reference are required; no calibration is invented.')
    indices=[names.index(visible)+1,names.index('B08')+1]
    for index in indices:
        band=metadata.bands[index-1]
        units=[u.strip().lower() for u in (band.unit,band.tags.get('RADIOMETRIC_UNIT')) if u]
        if (any(u not in {'1','unitless','dimensionless','surface_reflectance','reflectance'} for u in units)
                or not np.isfinite([band.scale,band.offset]).all() or band.scale<=0):
            raise PipelineError(kind.upper()+'_CALIBRATION','Conflicting band units or invalid reflectance scaling.')
    return indices


def ndvi_summary(path,limits,registry,kind="ndvi"):
    checked=inspect_raster(path,limits=limits,registry=registry)
    if not checked.valid:raise PipelineError('INVALID_RASTER','NDVI input validation failed.')
    meta=checked.metadata;bands=validate_ndvi(meta,kind)
    count=excluded=0;total=0.0;low=float('inf');high=float('-inf')
    for y in range(0,meta.height,128):
        for x in range(0,meta.width,128):
            chunk=read_window(path,window=Window(x,y,min(128,meta.width-x),min(128,meta.height-y)),bands=bands,limits=limits,registry=registry)
            values=chunk.data.astype('float64')
            for i,index in enumerate(bands):
                band=meta.bands[index-1];values[i]=values[i]*band.scale+band.offset
            red,nir=values;denominator=red+nir
            valid=(chunk.masks!=0).all(axis=0)&np.isfinite(values).all(axis=0)&(values>=0).all(axis=0)&(values<=1).all(axis=0)&(denominator>0)
            ndvi=(nir[valid]-red[valid])/denominator[valid]
            if kind=="ndwi":ndvi=-ndvi
            count+=ndvi.size;excluded+=valid.size-ndvi.size
            if ndvi.size:total+=float(ndvi.sum());low=min(low,float(ndvi.min()));high=max(high,float(ndvi.max()))
    return {'operation':kind,'kind':'deterministic_index_summary','formula':'(B08 - B04) / (B08 + B04)' if kind=='ndvi' else '(B03 - B08) / (B03 + B08)',
            'bands':bands,'scale_offset':[{'scale':meta.bands[i-1].scale,'offset':meta.bands[i-1].offset} for i in bands],
            'valid_pixels':count,'excluded_pixels':excluded,'mean':total/count if count else None,
            'min':low if count else None,'max':high if count else None,
            'calibration_reference_observed':meta.tags.get('CALIBRATION_REFERENCE'),
            'limitations':['Metadata is observed, not authenticated calibration.','No cloud masking unless supplied in raster validity masks.','Index summary is not vegetation classification, AI inference or area estimation.']}
