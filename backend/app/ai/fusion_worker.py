"""Private stdio service. Run only with the isolated Fusion interpreter."""
import base64
import hashlib
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fusion_release import DIRECTORY, verify, MODEL


def main(device):
    files=verify()
    # Never execute stale bytecode, user-selected modules or an unpinned source.
    source=(DIRECTORY/'fusion_inference.py').read_bytes()
    if hashlib.sha256(source).hexdigest()!=files['fusion_inference.py']['sha256']:
        raise ValueError('Release code changed.')
    namespace={'__name__':'fusion_inference'}
    exec(compile(source,'fusion_inference.py','exec'),namespace)
    import torch
    from PIL import Image
    instance=uuid.uuid4().hex
    engine=None
    for line in sys.stdin.buffer:
        try:
            packet=json.loads(line)
            start=time.monotonic()
            reused=engine is not None
            if engine is None:
                engine=namespace['FusionV1'](model_directory=DIRECTORY,device=device)
            if device=='cuda':
                torch.cuda.reset_peak_memory_stats()
            optical,sar=[Image.frombytes('RGB',(120,120),base64.b64decode(b,validate=True)) for b in packet['images']]
            result=engine.predict(question=packet['question'],optical_image=optical,sar_image=sar,task=packet['task'])
            if result['model_id']!=MODEL or result['task']!=packet['task'] or result['image_tokens']!=128:
                raise ValueError('Incorrect model response.')
            result.update(device=device,instance=instance,reused=reused,processing_seconds=time.monotonic()-start,
                          peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated() if device=='cuda' else 0)
        except Exception as exc:
            result={'error':'MODEL_MEMORY' if 'out of memory' in str(exc).lower() else 'FUSION_WORKER'}
        print(json.dumps(result),flush=True)


if __name__=='__main__':
    main(sys.argv[1])
