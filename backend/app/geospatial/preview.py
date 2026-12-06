"""Bounded metadata-mapped RGB or explicitly labelled first-band visualization."""
import base64
import struct
import zlib
import numpy as np
from backend.app.pipeline.files import PipelineError
from .validation import open_checked


def preview(path,limits,registry):
    with open_checked(path,limits,registry) as (src,local_path,benchmark_id):
        if np.dtype(src.dtypes[0]).kind!='c':
            from .metadata import extract_metadata
            from backend.app.ai.optical import rgb_mapping
            metadata,_=extract_metadata(src,local_path,benchmark_id=benchmark_id)
            try:indices,_=rgb_mapping(metadata)
            except PipelineError:indices=None
            return _render_preview(src,indices)
    # Raise after closing the raster context, which translates ValueErrors from
    # its body to decode failures. This is an unsupported representation, not corruption.
    raise PipelineError('COMPLEX_SAMPLES','Complex previews require an explicit amplitude/power conversion.')


def _render_preview(src,indices=None):
    ratio=min(1,256/max(src.width,src.height))
    width=max(1,int(src.width*ratio));height=max(1,int(src.height*ratio))
    data=src.read(indices or [1],out_shape=(len(indices or [1]),height,width),masked=True)
    masks=~np.ma.getmaskarray(data)&np.isfinite(data.data)
    valid=masks.all(axis=0)
    pixels=np.zeros((height,width,4),dtype=np.uint8)
    if valid.any():
        for channel in range(3):
            values=data.data[channel if indices else 0].astype('float64')
            if indices and src.dtypes[0]=='uint8':
                values=values/255
            else:
                lo,hi=np.percentile(values[valid],[2,98])
                values=np.clip((values-lo)/max(float(hi-lo),1e-12),0,1)
            pixels[:,:,channel]=(np.where(valid,values,0)*255).astype('uint8')
    pixels[:,:,3]=valid.astype('uint8')*255
    def chunk(name,body):return struct.pack('>I',len(body))+name+body+struct.pack('>I',zlib.crc32(name+body)&0xffffffff)
    scan=b''.join(b'\0'+row.tobytes() for row in pixels)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b'')
    return {'png_base64':base64.b64encode(png).decode(),'width':width,'height':height,
            'band':None if indices else 1,'bands':indices or [1],
            'meaning':('Metadata-mapped RGB preview; non-byte samples use display percentiles. ' if indices else 'First-band percentile-stretched preview. ')+
                      'Not calibrated reflectance, AI evidence or full-resolution analysis.'}
