"""Explicit operator smoke check on real local imagery; never a benchmark score.

Run with project Python. PNG/JPEG here are operator-supplied benchmark smoke inputs,
not an HTTP admission bypass. Output includes exact input hashes and raw answers.
"""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.app.ai.lora import SmolVLMLoraAdapter,sha256
from backend.app.ai.registry import inspect_artifacts
from backend.app.ai.preprocessing import PreparedArray
from backend.app.schemas.models import ModelMetadata,InferenceRequest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--export',type=Path,required=True)
    p.add_argument('--images',type=Path,nargs='+',required=True)
    p.add_argument('--question',action='append',required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():raise SystemExit('Refusing to overwrite inference evidence.')
    import numpy as np
    import psutil
    from PIL import Image
    folder=args.export.absolute()
    card=ModelMetadata.model_validate_json((folder/'metadata.json').read_text())
    inspect_artifacts(card,folder/'resources')
    if len(args.images)!=len(card.inputs):raise SystemExit('Image count must match the checkpoint task.')
    inputs=[]
    for index,path in enumerate(args.images):
        with Image.open(path) as image:
            if image.width*image.height>16_000_000:raise SystemExit('Smoke input too large.')
            image=image.convert('RGB')
            values=np.moveaxis(np.asarray(image),-1,0).astype('float32')/255
        inputs.append(PreparedArray(values,np.ones(values.shape,bool),{
            'image_id':f'{index+1:032x}','sha256':sha256(path.absolute()),'role':card.inputs[index].role,
            'source':str(path),'scope':'operator benchmark smoke; no independent validation claim'}))
    adapter=SmolVLMLoraAdapter()
    started=time.perf_counter()
    evidence={'model_id':card.model_id,'input_hashes':[i.recipe for i in inputs],'questions':[],
              'independent_validation':False,'errors':[]}
    try:
        adapter.load(card,folder/'resources')
        evidence['load_seconds']=time.perf_counter()-started
        print('MODEL LOADED '+card.model_id,flush=True)
        for question in args.question:
            request=InferenceRequest(model_id=card.model_id,model_version=card.version,task=card.tasks[0],
                preprocessing_version=card.preprocessing_version,question=question)
            result=adapter.infer(request,inputs)
            entry={'question':question,'prediction':result.model_dump(mode='json'),
                   'runtime':dict(adapter.environment),'rss_bytes':psutil.Process().memory_info().rss,
                   'peak_rss_bytes':getattr(psutil.Process().memory_info(),'peak_wset',None)}
            evidence['questions'].append(entry)
            print(json.dumps(entry),flush=True)
    except Exception as exc:
        evidence['errors'].append({'type':type(exc).__name__,'message':str(exc)})
        raise
    finally:
        adapter.close()
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(evidence,indent=2),encoding='utf-8')


if __name__=='__main__':main()
