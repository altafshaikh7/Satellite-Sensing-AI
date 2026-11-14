"""Tile-wise raw-sample statistics; no radiometric or area interpretation."""
import numpy as np
from rasterio.windows import Window
from .validation import inspect_raster
from .raster_reader import read_window
from backend.app.pipeline.files import PipelineError


def band_statistics(path,limits,registry):
    checked=inspect_raster(path,limits=limits,registry=registry)
    if not checked.valid:raise PipelineError('INVALID_RASTER','Statistics require a validated raster.')
    meta=checked.metadata
    if any(np.dtype(b.dtype).kind=='c' for b in meta.bands):
        raise PipelineError('COMPLEX_SAMPLES','Complex statistics require an explicit amplitude/power policy; imaginary samples cannot be discarded.')
    if meta.count>32:raise PipelineError('STATISTICS_LIMIT','At most 32 bands per statistics operation.')
    reports=[]
    for band in meta.bands:
        n=0;mean=0.0;m2=0.0;lo=float('inf');hi=float('-inf')
        def tiles():
            for y in range(0,meta.height,128):
                for x in range(0,meta.width,128):
                    chunk=read_window(path,window=Window(x,y,min(128,meta.width-x),min(128,meta.height-y)),bands=[band.index],limits=limits,registry=registry)
                    values=chunk.data[0].astype('float64')
                    yield values[(chunk.masks[0]!=0)&np.isfinite(values)]
        for values in tiles():
            if not values.size:continue
            count=values.size;local=float(values.mean());delta=local-mean;new_n=n+count
            m2+=float(((values-local)**2).sum())+delta*delta*n*count/new_n
            mean+=delta*count/new_n;n=new_n
            lo=min(lo,float(values.min()));hi=max(hi,float(values.max()))
        histogram=[0]*16;edges=[]
        if n:
            edges=np.linspace(lo,hi if hi>lo else lo+1,17)
            histogram=np.zeros(16,dtype='int64')
            for values in tiles():histogram+=np.histogram(values,bins=edges)[0]
            histogram=histogram.tolist();edges=edges.tolist()
        reports.append({'band':band.index,'name':band.description,'valid_pixels':int(n),
            'invalid_pixels':meta.width*meta.height-int(n),'valid_percent':100*n/(meta.width*meta.height),
            'min':lo if n else None,'max':hi if n else None,'mean':mean if n else None,
            'population_std':float(np.sqrt(max(0,m2/n))) if n else None,'histogram_counts':histogram,'histogram_edges':edges})
    return {'operation':'statistics','representation':'raw stored samples; scale/offset NOT applied',
            'bands':reports,'area':None,'limitation':'Pixel counts are not land area; masks do not certify cloud-free observations.'}
