"""Hash, pixel and geographic split audit on explicit bounded TIFF manifests."""
import argparse
from collections import Counter
import hashlib,json
from pathlib import Path
import numpy as np
import rasterio
from backend.app.pipeline.files import canonical
from training.contracts import Manifest,read_json,image_path

def pixels(path,spec):
    with rasterio.open(path) as ds:
        if ds.driver!='GTiff' or ds.width*ds.height>4_000_000:raise ValueError('Bounded TIFF required')
        if not spec.min_width<=ds.width<=spec.max_width or not spec.min_height<=ds.height<=spec.max_height:raise ValueError('Dimensions outside preprocessing contract')
        if spec.exact_width and ds.width!=spec.exact_width or spec.exact_height and ds.height!=spec.exact_height:raise ValueError('Exact dimensions differ')
        if max(spec.band_indices)>ds.count or (not spec.allow_extra_bands and ds.count!=len(spec.bands)):raise ValueError('Band contract mismatch')
        if spec.require_crs and not ds.crs:raise ValueError('CRS missing')
        descriptions=[ds.descriptions[i-1] for i in spec.band_indices]
        if descriptions!=spec.bands:raise ValueError('Band descriptions must match reviewed identities')
        if spec.sensor and ds.tags().get('SENSOR')!=spec.sensor:raise ValueError('Sensor differs')
        if spec.source_resolution and not np.allclose(ds.res,spec.source_resolution,rtol=0,atol=1e-6):raise ValueError('Resolution differs')
        a=ds.read(spec.band_indices,masked=True)
        if np.iscomplexobj(a) or np.ma.getmaskarray(a).any() or not np.isfinite(a.data).all():raise ValueError('Only fully valid finite real samples supported')
        scale=np.array(spec.scaling.scale)[:,None,None];offset=np.array(spec.scaling.offset)[:,None,None]
        values=(a.data.astype('float32')*scale+offset-np.array(spec.scaling.mean)[:,None,None])/np.array(spec.scaling.std)[:,None,None]
        if spec.representation=='rgb' and (values.min()<0 or values.max()>1):raise ValueError('RGB outside [0,1]; no silent stretch')
        meta={'width':ds.width,'height':ds.height,'crs':ds.crs.to_string() if ds.crs else None,'transform':list(ds.transform),'bounds':list(ds.bounds)}
        return values,meta

def audit(manifest,root):
    m=Manifest.model_validate(manifest);cache={};pixel_splits={};geography=[];counts=Counter();warnings=[]
    for r in m.records:
        metas=[]
        for im in r.images:
            # Recheck each declared path even if another record has the same hash.
            p=image_path(root,im)
            if im.sha256 not in cache:
                values,meta=pixels(p,m.preprocessing)
                signature=hashlib.sha256(str(values.shape).encode()+values.astype('<f4').tobytes()).hexdigest()
                cache[im.sha256]=(signature,meta)
            signature,meta=cache[im.sha256];metas.append(meta)
            if signature in pixel_splits and pixel_splits[signature]!=r.split:raise ValueError('Decoded pixel duplicate crosses splits')
            pixel_splits[signature]=r.split
            if meta['crs']:geography.append((r.split,im.sha256,meta))
        if len(metas)==2 and metas[0]!=metas[1]:raise ValueError('Temporal grids differ; explicit co-registration required')
        counts[r.split+':'+r.task]+=1
    # Sweep over geographic bounds per CRS: conservative overlap rejection across splits.
    for crs in {g[2]['crs'] for g in geography}:
        active=[]
        for split,sha,meta in sorted(set((s,h,json.dumps(m,sort_keys=True)) for s,h,m in geography if m['crs']==crs),key=lambda g:json.loads(g[2])['bounds'][0]):
            b=json.loads(meta)['bounds'];active=[g for g in active if g[2][2]>b[0]]
            for other,_,a in active:
                if other!=split and min(a[3],b[3])>max(a[1],b[1]):raise ValueError('Geographic overlap crosses splits')
            active.append((split,sha,b))
    if len({r.group for r in m.records if r.split=='train'})<10:warnings.append('Fewer than ten training groups; limited geographic coverage')
    warnings+=['Declared groups/licenses require source review; no guarantee of geographic independence across different CRS.', 'Exact decoded duplicates checked; perceptual near-duplicate and label/answerability review still required.']
    return {'manifest_sha256':hashlib.sha256(canonical(m)).hexdigest(),'records':len(m.records),'unique_images':len(cache),'counts':dict(counts),'groups':dict(Counter(r.split for r in {x.group:x for x in m.records}.values())),'warnings':warnings,'training_executed':False}

def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--root',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    report=audit(read_json(a.manifest),a.root)
    with Path(a.output).open('x',encoding='utf-8') as out:json.dump(report,out,indent=2,allow_nan=False)
if __name__=='__main__':main()
