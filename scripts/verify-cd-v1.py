"""Explicit private real-weight CPU/CUDA parity checks; never an accuracy claim.

Use a genuine uint8 RGB512 before/after TIFF pair. Controls are labeled separately.
The application remains CPU-only; this script tests isolated CUDA feasibility.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import rasterio
import torch
from backend.app.ai.change import SOURCE_SHA256, mask_statistics
from training.change_model import SatQuerySiameseUNet


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--weights',type=Path,required=True)
    parser.add_argument('--before',type=Path,required=True)
    parser.add_argument('--after',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--device',choices=['cpu','cuda'],default='cpu')
    args=parser.parse_args()
    if args.output.exists():raise ValueError('Preserve previous evidence; choose a new output directory.')
    if hashlib.sha256(args.weights.read_bytes()).hexdigest()!=SOURCE_SHA256:raise ValueError('Unexpected source weights')
    if args.device=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA unavailable; no fallback')
    torch.set_num_threads(4)
    state=torch.load(args.weights,map_location='cpu',weights_only=True)
    model=SatQuerySiameseUNet();expected=model.state_dict()
    if state.keys()!=expected.keys() or any(v.shape!=expected[k].shape or v.dtype!=expected[k].dtype or not torch.isfinite(v).all() for k,v in state.items()):raise ValueError('Invalid weights')
    start=time.perf_counter();model.load_state_dict(state,strict=True);model.to(args.device).eval()
    if args.device=='cuda':torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
    report={'scope':'Real source weights; no reference mask or new accuracy measurement','device':args.device,
        'torch':torch.__version__,'load_seconds':time.perf_counter()-start,'source_sha256':SOURCE_SHA256,'runs':[],'inputs':[]}
    tensors=[];masks=[];grids=[]
    for path in [args.before,args.after]:
        with rasterio.open(path) as src:
            a=src.read([1,2,3]);valid=(src.read_masks([1,2,3])>0).all(0)
            if a.shape!=(3,512,512) or a.dtype!=np.uint8:raise ValueError('RGB512 required')
            grids.append((src.crs,src.transform));a=a.astype('float32')/255;a[:,~valid]=0
        tensors.append(torch.from_numpy(a).unsqueeze(0).to(args.device));masks.append(valid)
        report['inputs'].append({'name':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    if grids[0]!=grids[1]:raise ValueError('Grids differ')
    args.output.mkdir(parents=True)
    with torch.inference_mode():
        for label,ai,bi in [('temporal-cold',0,1),('temporal-warm',0,1),('identical-control',0,0),('reversed-control',1,0)]:
            start=time.perf_counter();logits=model(tensors[ai],tensors[bi])
            if args.device=='cuda':torch.cuda.synchronize()
            seconds=time.perf_counter()-start
            if not torch.isfinite(logits).all():raise ValueError('Nonfinite output')
            values=logits.cpu().numpy();mask=(1/(1+np.exp(-values[0,0]))>=.5).astype('uint8')
            mask[~(masks[ai]&masks[bi])]=255
            np.save(args.output/(label+'-logits.npy'),values);np.save(args.output/(label+'-mask.npy'),mask)
            report['runs'].append({'variant':label,'seconds':seconds,**mask_statistics(mask)})
    report['warm_mask_equal']=bool(np.array_equal(np.load(args.output/'temporal-cold-mask.npy'),np.load(args.output/'temporal-warm-mask.npy')))
    report['reversed_mask_equal']=bool(np.array_equal(np.load(args.output/'temporal-cold-mask.npy'),np.load(args.output/'reversed-control-mask.npy')))
    if args.device=='cuda':report['gpu_peak_allocated_bytes']=torch.cuda.max_memory_allocated();report['gpu_name']=torch.cuda.get_device_name()
    try:
        import psutil
        report['process_rss_at_completion_bytes']=psutil.Process().memory_info().rss
    except ImportError:report['process_rss_at_completion_bytes']=None
    (args.output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':main()
