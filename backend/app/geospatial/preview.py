"""Bounded first-band visualization only; never a model input or RGB assertion."""
import base64
import struct
import zlib
import numpy as np
from backend.app.pipeline.files import PipelineError
from .validation import open_checked


def preview(path,limits,registry):
    with open_checked(path,limits,registry) as (src,_,__):
        if np.dtype(src.dtypes[0]).kind!='c':
            return _render_preview(src)
    # Raise after closing the raster context, which translates ValueErrors from
    # its body to decode failures. This is an unsupported representation, not corruption.
    raise PipelineError('COMPLEX_SAMPLES','Complex previews require an explicit amplitude/power conversion.')


def _render_preview(src):
    ratio=min(1,256/max(src.width,src.height))
    width=max(1,int(src.width*ratio));height=max(1,int(src.height*ratio))
    data=src.read(1,out_shape=(height,width),masked=True)
    valid=~np.ma.getmaskarray(data)&np.isfinite(data.data)
    pixels=np.zeros((height,width,4),dtype=np.uint8)
    if valid.any():
        lo,hi=np.percentile(data.data[valid],[2,98])
        values=np.clip((data.data.astype('float64')-lo)/max(float(hi-lo),1e-12),0,1)
        values=np.where(valid,values,0)
        pixels[:,:,:3]=(values[:,:,None]*255).astype('uint8')
    pixels[:,:,3]=valid.astype('uint8')*255
    def chunk(name,body):return struct.pack('>I',len(body))+name+body+struct.pack('>I',zlib.crc32(name+body)&0xffffffff)
    scan=b''.join(b'\0'+row.tobytes() for row in pixels)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b'')
    return {'png_base64':base64.b64encode(png).decode(),'width':width,'height':height,
            'band':1,'meaning':'First-band percentile-stretched preview; not calibrated RGB, AI evidence or full-resolution analysis.'}
