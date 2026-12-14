"""Reflectance tools on named, already aligned bands. No implicit calibration."""
from contextlib import ExitStack
import base64
import math
import re

import numpy as np
import rasterio
from rasterio.windows import Window
from rasterio.io import MemoryFile

from backend.app.pipeline.files import PipelineError
from .validation import inspect_raster, open_checked
from .pair_validator import validate_pair

S2 = dict(blue='B02', green='B03', red='B04', nir='B08', swir1='B11', swir2='B12', edge='B05')
OLI = dict(blue='B02', green='B03', red='B04', nir='B05', swir1='B06', swir2='B07')
BANDS = dict(ndvi=('red','nir'), ndwi=('green','nir'), mndwi=('green','swir1'),
             ndbi=('swir1','nir'), savi=('red','nir'), evi=('red','nir','blue'),
             nbr=('nir','swir2'), ndre=('edge','nir'), true_color=('red','green','blue'),
             false_color=('nir','red','green'), delta_ndvi=('red','nir'))
COMPOSITES = {'true_color','false_color'}


def sensor_map(meta, kind):
    tags = {k.upper(): v.strip().upper().replace('_','-').replace(' ','-') for k,v in meta.tags.items()}
    platforms = set()
    for k in ('PLATFORM','SATELLITE','SPACECRAFT_ID','SENSOR','SENSOR_NAME'):
        if not tags.get(k):
            continue
        if re.fullmatch(r'SENTINEL-?2[A-C]?|S2[A-C]?|MSI',tags[k]):
            platforms.add('S2')
        elif re.fullmatch(r'LANDSAT-?[89]|OLI(?:-2|-TIRS)?|L[89]',tags[k]):
            platforms.add('OLI')
        else:
            raise PipelineError('UNSUPPORTED_SENSOR','Supported profiles are Sentinel-2 MSI and Landsat 8/9 OLI.')
    if len(platforms)>1:
        raise PipelineError('UNSUPPORTED_SENSOR','Sensor identities disagree.')
    if not platforms and kind not in ('ndvi','ndwi'):
        raise PipelineError('UNSUPPORTED_SENSOR','Provide an explicit sensor tag for this operation.')
    return OLI if 'OLI' in platforms else S2


def names(meta,kind):
    result=[]
    for b in meta.bands:
        labels=set()
        for text in (b.description,b.tags.get('BAND_NAME')):
            if text:
                label=text.strip().upper()
                match=re.fullmatch(r'(?:SR_)?B0?(\d{1,2})',label)
                labels.add(f'B{int(match[1]):02}' if match else label)
        if len(labels)>1:
            raise PipelineError(kind.upper()+'_BANDS','Conflicting spectral band identities.')
        result.append(next(iter(labels),None))
    return result


def validate_ndvi(metadata,kind='ndvi'):
    if kind not in BANDS:
        raise ValueError('Unsupported spectral operation.')
    if any(np.dtype(b.dtype).kind=='c' for b in metadata.bands):
        raise PipelineError('COMPLEX_SAMPLES','Reflectance indices require real samples.')
    mapping=sensor_map(metadata,kind)
    if mapping is S2 and any(str(label or '').strip().upper().startswith('SR_B')
                             for b in metadata.bands for label in (b.description,b.tags.get('BAND_NAME'))):
        raise PipelineError('UNSUPPORTED_SENSOR','Landsat SR_B labels require explicit OLI metadata.')
    required=[mapping.get(role) for role in BANDS[kind]]
    labels=names(metadata,kind)
    if metadata.modality!='multispectral' or None in required or any(labels.count(k)!=1 for k in required):
        raise PipelineError(kind.upper()+'_BANDS',f'{kind.upper()} needs unique supported bands {required}.')
    if mapping is S2 and not any(metadata.tags.get(k) for k in ('PLATFORM','SATELLITE','SPACECRAFT_ID','SENSOR','SENSOR_NAME')):
        raw={str(v).strip().upper() for b in metadata.bands for v in (b.description,b.tags.get('BAND_NAME')) if v}
        if not set(required)<=raw:
            raise PipelineError('UNSUPPORTED_SENSOR','Unqualified aliases need explicit Sentinel-2 or Landsat metadata.')
    tags={k.upper():v for k,v in metadata.tags.items()}
    if tags.get('RADIOMETRIC_UNIT')!='surface_reflectance' or not tags.get('CALIBRATION_REFERENCE','').strip():
        raise PipelineError(kind.upper()+'_CALIBRATION','Surface-reflectance units and a calibration reference are required.')
    indices=[labels.index(k)+1 for k in required]
    for index in indices:
        b=metadata.bands[index-1]
        units=[u.strip().lower() for u in (b.unit,b.tags.get('RADIOMETRIC_UNIT')) if u]
        if (any(u not in {'1','unitless','dimensionless','surface_reflectance','reflectance'} for u in units)
                or not np.isfinite([b.scale,b.offset]).all() or b.scale<=0
                or (np.dtype(b.dtype).kind in 'iu' and b.scale>=1)):
            raise PipelineError(kind.upper()+'_CALIBRATION','Conflicting band units or invalid reflectance scaling.')
    for mask in ('SCL','QA_PIXEL','QA_RADSAT','CLOUD_MASK'):
        if labels.count(mask)>1 or (mask in labels and
                ((mask=='SCL' and mapping is OLI) or (mask.startswith('QA_') and mapping is S2))):
            raise PipelineError('INVALID_MASK','Ambiguous or sensor-incompatible quality mask.')
    if getattr(metadata,'georeferenced',False):
        a,b,_,d,e,_=metadata.transform
        if not np.isfinite(metadata.transform).all() or not a*e-b*d or min(metadata.resolution)<=0:
            raise PipelineError('INVALID_GRID','Invalid spectral grid.')
        if any(tags.get(k) for k in ('PLATFORM','SATELLITE','SPACECRAFT_ID','SENSOR','SENSOR_NAME')):
            crs=rasterio.crs.CRS.from_wkt(metadata.crs)
            native=30 if mapping is OLI else 20 if any(x in required for x in ('B05','B11','B12')) else 10
            if (not crs.is_projected or crs.linear_units!='metre' or
                    not np.allclose(metadata.resolution,native)) and not tags.get('RESAMPLING','').strip():
                raise PipelineError('INVALID_GRID','Non-native spectral grid needs explicit resampling provenance.')
            if mapping is S2 and native==20 and len(required)>1 and not tags.get('RESAMPLING','').strip():
                raise PipelineError('INVALID_GRID','Mixed native resolutions require explicit alignment and resampling provenance.')
    return indices


def validate_inputs(metas,kind):
    indices=[validate_ndvi(meta,kind) for meta in metas]
    if kind=='delta_ndvi':
        from backend.app.schemas.raster import PairStatus, ValidationResult
        pair=validate_pair([ValidationResult(metadata=m) for m in metas],workflow='bitemporal')
        a,b=metas
        if (pair.status!=PairStatus.COMPATIBLE or sensor_map(a,kind)!=sensor_map(b,kind)
                or (a.width,a.height,a.crs,a.transform)!=(b.width,b.height,b.crs,b.transform)):
            raise PipelineError('PAIR_INCOMPATIBLE','Use ordered dates with the same sensor profile and exact grid.')
    return indices


def compute(kind,values):
    a,b=values[:2]
    if kind=='savi':
        num,den=1.5*(b-a),b+a+0.5
    elif kind=='evi':
        num,den=2.5*(b-a),b+6*a-7.5*values[2]+1
    else:
        num,den=(b-a if kind in ('ndvi','ndre','delta_ndvi') else a-b),a+b
    return np.divide(num,den,out=np.full_like(num,np.nan),where=np.abs(den)>1e-8)


def _tile(src,meta,idx,kind,window):
    labels=names(meta,kind)
    data=src.read(idx,window=window,masked=True).astype('float64').filled(np.nan)
    for x,i in zip(data,idx,strict=True):
        b=meta.bands[i-1]
        x*=b.scale
        x+=b.offset
    valid=np.isfinite(data).all(0)&(data>=0).all(0)&(data<=1).all(0)
    for mask in ('SCL','QA_PIXEL','QA_RADSAT','CLOUD_MASK'):
        if mask in labels:
            q=src.read(labels.index(mask)+1,window=window,masked=True).astype('float64').filled(-1)
            valid&=(q>=0)&(q<=65535)&(q==np.floor(q))
            if mask=='SCL':
                valid&=np.isin(q,[4,5,6])
            elif mask=='QA_PIXEL':
                valid&=(np.where(valid,q,1).astype('uint16')&63)==0
            else:
                valid&=q==0
    result=data if kind in COMPOSITES else compute(kind,data)[None]
    result[:,~valid]=np.nan
    return result


def _png(data, composite, span):
    valid=np.isfinite(data).all(0)
    v=np.nan_to_num(data)
    if composite:
        rgb=np.clip(v/0.35,0,1)
    else:
        t=np.clip((v[0]/span+1)/2,0,1)
        colors=np.array([[133,55,10],[248,248,235],[0,105,95]])
        rgb=np.array([np.interp(t,[0,.5,1],c) for c in colors.T])/255
    with MemoryFile() as mem:
        with mem.open(driver='PNG',height=valid.shape[0],width=valid.shape[1],count=4,dtype='uint8') as out:
            out.write(np.rint(np.concatenate([rgb,valid[None]])*255).astype('uint8'))
        return base64.b64encode(mem.read()).decode('ascii')


def spectral(paths,limits,registry,kind,output=None,threshold=None,budget=1024**3):
    observations=[inspect_raster(p,limits=limits,registry=registry) for p in paths]
    if not all(x.valid for x in observations):
        raise PipelineError('INVALID_RASTER','Spectral input validation failed.')
    metas=[x.metadata for x in observations]
    indices=validate_inputs(metas,kind)
    meta=metas[0]
    composite=kind in COMPOSITES
    channels=3 if composite else 1
    if output and (meta.width*meta.height*channels*4>budget or min(limits.max_read_bytes,budget)<256):
        raise PipelineError('RESOURCE_LIMIT','Spectral raster exceeds budget.')
    size=min(256,math.isqrt(limits.max_read_bytes//256))
    if not size:
        raise PipelineError('RESOURCE_LIMIT','Spectral tile exceeds read budget.')
    step=max(1,math.ceil(max(meta.width,meta.height)/256))
    thumb=np.full((channels,math.ceil(meta.height/step),math.ceil(meta.width/step)),np.nan)
    background=None
    if not composite:
        try:
            rgb=validate_ndvi(meta,'true_color')
        except PipelineError:
            pass  # RGB is optional and must pass its own band and grid checks.
        else:
            background=np.full((3,*thumb.shape[1:]),np.nan)
    span=2 if kind=='delta_ndvi' else 1
    edges=np.linspace(0 if composite else -span,span,17)
    hist=np.zeros((channels,16),dtype='int64')
    totals=np.zeros(channels)
    lo=np.full(channels,np.inf)
    hi=-lo
    count=above=0
    with ExitStack() as stack:
        sources=[stack.enter_context(open_checked(p,limits,registry))[0] for p in paths]
        if output:
            out=stack.enter_context(rasterio.open(output,'w',driver='GTiff',width=meta.width,height=meta.height,
                count=channels,dtype='float32',crs=meta.crs,transform=sources[0].transform,nodata=np.nan))
            out.update_tags(OPERATION=kind,CALIBRATION_REFERENCE=meta.tags.get('CALIBRATION_REFERENCE','observed'))
            for i,label in enumerate(BANDS[kind] if composite else [kind],1):
                out.set_band_description(i,label)
        for y in range(0,meta.height,size):
            for x in range(0,meta.width,size):
                win=Window(x,y,min(size,meta.width-x),min(size,meta.height-y))
                vals=[_tile(src,m,idx,kind,win) for src,m,idx in zip(sources,metas,indices,strict=True)]
                v=vals[1]-vals[0] if kind=='delta_ndvi' else vals[0]
                if output:out.write(v.astype('float32'),window=win)
                samples=v[:,(-y)%step::step,(-x)%step::step]
                i,j=math.ceil(y/step),math.ceil(x/step)
                thumb[:,i:i+samples.shape[1],j:j+samples.shape[2]]=samples
                if background is not None:
                    base=_tile(sources[0],meta,rgb,'true_color',win)
                    background[:,i:i+samples.shape[1],j:j+samples.shape[2]]=base[:,(-y)%step::step,(-x)%step::step]
                good=v[:,np.isfinite(v).all(0)]
                if good.size:
                    count+=good.shape[1]
                    totals+=good.sum(1)
                    lo=np.minimum(lo,good.min(1))
                    hi=np.maximum(hi,good.max(1))
                    if threshold is not None:above+=int(np.sum(good[0]>threshold))
                    for h,c in zip(hist,good,strict=True):h+=np.histogram(c,bins=edges)[0]
    def result(values):
        return (values.tolist() if composite else float(values[0])) if count else None
    formula={'savi':'1.5 (nir-red)/(nir+red+0.5)','evi':'2.5 (nir-red)/(nir+6 red-7.5 blue+1)',
             'delta_ndvi':'NDVI(after) - NDVI(before)','ndvi':'(nir-red)/(nir+red)','ndre':'(nir-edge)/(nir+edge)'}
    a,b=BANDS[kind][:2]
    return dict(operation=kind,kind='deterministic_spectral',formula=', '.join(BANDS[kind]) if composite else formula.get(kind,f'({a}-{b})/({a}+{b})'),
        profiles=['Landsat OLI' if sensor_map(m,kind) is OLI else 'Sentinel-2 band convention' for m in metas],
        grid=dict(width=meta.width,height=meta.height,crs=meta.crs,transform=meta.transform),
        per_input_scaling=[[[m.bands[i-1].scale,m.bands[i-1].offset] for i in ix] for m,ix in zip(metas,indices)],
        bands=indices[0],input_bands=[[names(m,kind)[i-1] for i in ix] for m,ix in zip(metas,indices)],
        scale_offset=[dict(scale=meta.bands[i-1].scale,offset=meta.bands[i-1].offset) for i in indices[0]],
        calibration_reference_observed=meta.tags.get('CALIBRATION_REFERENCE'),dates=[m.acquisition_date for m in metas],
        valid_pixels=count,excluded_pixels=meta.width*meta.height-count,mean=result(totals/max(count,1)),min=result(lo),max=result(hi),
        threshold=threshold,above_pixels=above if threshold is not None else None,
        above_percent=100*above/count if threshold is not None and count else None,
        histogram_edges=edges.tolist(),histogram_counts=hist.tolist(),outside_histogram=(count-hist.sum(1)).tolist(),
        background_png=_png(background,True,1) if background is not None else None,
        png_base64=_png(thumb,composite,span),legend='0–0.35 reflectance display stretch' if composite else f'Brown −{span} · Ivory 0 · Teal +{span}. Display clipped only.',
        masks=[[k for k in names(m,kind) if k in ('SCL','CLOUD_MASK','QA_PIXEL','QA_RADSAT')] for m in metas],
        limitations=['Observed calibration and grid tags require independent provenance checks.',
                     'Only embedded quality and validity masks are used. Transparent pixels are excluded.',
                     'Index thresholds are exploratory. No land-cover classification, physical area or model confidence.'])


def ndvi_summary(path,limits,registry,kind='ndvi'):
    return spectral([path],limits,registry,kind)
