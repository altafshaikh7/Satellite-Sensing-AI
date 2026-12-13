"""Private opt-in process tests. Uses synthetic encoded patches, never scores accuracy."""
import base64
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.app.ai.fusion import pixels
from backend.app.ai.fusion_pool import Engine
from backend.app.ai.fusion_release import ROOT,verify
from backend.app.pipeline.files import PipelineError
from backend.app.schemas.raster import Limits


def main():
    files=verify()
    print('Manifest verified:',len(files),flush=True)
    data=ROOT/'local_tests'
    row=json.loads((data/'LOCAL_CPU_INFERENCE_REPORT.json').read_bytes())['results'][0]
    def encode(name,role):
        value=pixels(data/'tiff_validation'/name,dict(role=role),Limits(),None)
        return base64.b64encode(value).decode('ascii')
    packet=dict(task='binary',question=row['question'],images=[
        encode('synthetic_optical.tif','optical'),encode('synthetic_sar_rgb.tif','sar')])
    engine=Engine()
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        (folder/'fusion-in.json').write_text(json.dumps(packet))
        try:
            for code in ['TIMEOUT','CANCELLED']:
                deadline=time.monotonic()+.35
                def interrupt():
                    if time.monotonic()>deadline:
                        raise PipelineError(code,'Interrupted at parent control boundary.')
                try:engine.serve(folder,interrupt,8*1024**3)
                except PipelineError as exc:assert exc.code==code
                else:raise AssertionError('Worker did not stop')
                assert engine.process is None and not (folder/'fusion-out.json').exists()
                print(code,'reaped',flush=True)
            end=time.monotonic()+180
            def guard():
                if time.monotonic()>end:raise TimeoutError()
            engine.serve(folder,guard,8*1024**3)
            result=json.loads((folder/'fusion-out.json').read_bytes())
            assert result['prediction']==row['prediction'] and result['device']=='cpu'
            print('Recovery with verified third channel:',result['prediction'],flush=True)
            process=engine.process
        finally:engine.stop()
        assert process.poll() is not None
    assert not folder.exists()
    print('Shutdown and temporary cleanup PASS')


if __name__=='__main__':main()
