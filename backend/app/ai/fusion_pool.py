"""One persistent engine per local server. Only bounded pixel data crosses stdin."""
import atexit
import json
import os
from pathlib import Path
import queue
import subprocess
import threading

from .fusion_release import PYTHON, ROOT
from backend.app.pipeline.files import PipelineError, read_json, write_json
from backend.app.pipeline.runner import resident_bytes

LIMIT=256*1024
lock=threading.Lock()


class Engine:
    process=None

    def stop(self):
        p=self.process
        if p is not None:
            if p.poll() is None:
                p.kill()
            p.wait(timeout=5)
            p.stdin.close()
            p.stdout.close()
            self.process=None

    def exchange(self,packet,device,check,budget):
        if self.process is None or self.process.poll() is not None or self.device!=device:
            self.stop()
            self.device=device
            env={k:v for k,v in os.environ.items() if k.upper() in
                 ('SYSTEMROOT','WINDIR','TEMP','TMP','PATH','USERPROFILE','USERNAME','LOCALAPPDATA','APPDATA','SYSTEMDRIVE')}
            env.update(SATQUERY_FUSION_ROOT=str(ROOT),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='2',TOKENIZERS_PARALLELISM='false')
            if not PYTHON.is_absolute() or not PYTHON.is_file():
                raise PipelineError('FUSION_WORKER','Private Fusion interpreter unavailable.')
            self.process=subprocess.Popen([str(PYTHON),'-I','-B','-u',str(Path(__file__).with_name('fusion_worker.py')),device],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        p=self.process
        reply=queue.Queue(maxsize=1)
        def communicate():
            try:
                p.stdin.write(json.dumps(packet).encode()+b'\n')
                p.stdin.flush()
                reply.put(json.loads(p.stdout.readline(LIMIT)))
            except (ValueError,OSError):
                reply.put({'error':'FUSION_WORKER'})
        threading.Thread(target=communicate,daemon=True).start()
        while True:
            check()
            if p.poll() is None and resident_bytes(p)>budget:
                raise PipelineError('MEMORY_LIMIT','Fusion memory budget exceeded.')
            try:return reply.get(timeout=.05)
            except queue.Empty:continue

    def serve(self,directory,check,budget):
        packet=read_json(directory/'fusion-in.json',LIMIT)
        device=os.getenv('SATQUERY_DEVICE','cpu')
        try:
            result=self.exchange(packet,device,check,budget)
            if result.get('error')=='MODEL_MEMORY' and device=='cuda' and os.getenv('SATQUERY_FUSION_CPU_FALLBACK')=='1':
                self.stop()
                check()
                result=self.exchange(packet,'cpu',check,budget)
                result['fallback']='CUDA memory exhausted'
            if result.get('error'):
                self.stop()
            write_json(directory/'fusion-out.json',result,LIMIT)
        except BaseException:
            self.stop()
            raise


engine=Engine()
atexit.register(engine.stop)
