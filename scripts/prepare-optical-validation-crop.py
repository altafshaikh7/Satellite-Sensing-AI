"""Create an explicit valid-data crop of an operator's RGB GeoTIFF, preserving CRS.

No invented imagery or georeferencing; source unchanged, output never overwritten.
This is preprocessing for a technical inference check, not an accuracy benchmark.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.windows import Window


def prepare(source,output):
    source,output=Path(source),Path(output)
    if output.exists() or output.with_suffix('.provenance.json').exists():raise FileExistsError('Output exists')
    with rasterio.open(source) as src:
        if src.count!=3 or [c.name for c in src.colorinterp]!=['red','green','blue'] or not src.crs:
            raise ValueError('Expected georeferenced three-band RGB')
        if src.width*src.height>16_000_000:raise ValueError('Operator crop inspection budget exceeded')
        values=src.read(masked=True);valid=(~np.ma.getmaskarray(values)&np.isfinite(values.data)).all(axis=0)
        chosen=None
        for size in [256,128,64]:
            for y in range(0,src.height-size+1,16):
                for x in range(0,src.width-size+1,16):
                    if valid[y:y+size,x:x+size].all():chosen=Window(x,y,size,size);break
                if chosen:break
            if chosen:break
        if chosen is None:raise ValueError('No fully valid crop of at least 64 x 64 RGB pixels found')
        profile=src.profile.copy();profile.update(width=size,height=size,transform=src.window_transform(chosen))
        data=src.read(window=chosen)
        output.parent.mkdir(parents=True,exist_ok=True)
        with rasterio.open(output,'w',**profile) as dst:
            dst.write(data);dst.colorinterp=src.colorinterp
            dst.update_tags(**src.tags(),SATQUERY_DERIVATION='Explicit valid-data window; technical model smoke only')
            for i,name in enumerate(src.descriptions,1):
                if name:dst.set_band_description(i,name)
        record={'source':str(source.absolute()),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'output_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'window':list(chosen.flatten()),
            'crs':str(src.crs),'transform':list(profile['transform']),'all_selected_pixels_valid':True,
            'scope':'Real raster crop, not independent scientific validation'}
        output.with_suffix('.provenance.json').write_text(json.dumps(record,indent=2))
        return record


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(prepare(a.source,a.output)))
