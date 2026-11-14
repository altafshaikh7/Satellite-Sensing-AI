"""Independent-process fault/coordination helper for synthetic software tests."""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from backend.app.pipeline.storage import Storage
from backend.app.pipeline.jobs import JobExecutor
from backend.app.pipeline.files import load_signing_key, PipelineError
from backend.app.pipeline.locks import FileLock, worker_slot
from backend.app.schemas.pipeline import Budgets
from backend.app.schemas.operations import OperationalPolicy


def main():
    config=json.loads(Path(sys.argv[1]).read_text())
    mode=sys.argv[2]
    identity=sys.argv[3]
    response=Path(sys.argv[4])
    storage=Storage(Path(config['root']),manifest_key=load_signing_key(Path(config['key_file'])),
        budgets=Budgets.model_validate(config['budgets']),operations=OperationalPolicy.model_validate(config['operations']))
    executor=JobExecutor(storage)
    manager=executor.lifecycle
    try:
        if mode in ('claim_crash','publication_crash','before_commit_crash','worker_parent_crash','active_hold'):
            original=executor._execute
            if mode=='publication_crash':
                import backend.app.pipeline.jobs as jobs
                write=jobs.write_json
                def interrupted_write(path,record,*a,**kw):
                    if record.completed_at is not None:
                        (path.parent/'interrupted.tmp').write_bytes(b'{"partial":')
                        os._exit(37)
                    return write(path,record,*a,**kw)
                jobs.write_json=interrupted_write
            if mode=='worker_parent_crash':
                import backend.app.pipeline.runner as runner
                popen=runner.subprocess.Popen
                def orphan(*a,**kw):
                    child=popen(*a,**kw)
                    request_path=Path(a[0][-1])
                    attempt=request_path.parent.parent.name
                    lock=FileLock(storage.root,'worker-'+attempt)
                    until=time.monotonic()+8
                    while time.monotonic()<until and child.poll() is None:
                        if not lock.acquire():
                            response.write_text(json.dumps({'worker_pid':child.pid,'attempt':attempt}))
                            os._exit(37)
                        lock.release();time.sleep(0.005)
                    raise RuntimeError('Could not observe real worker ownership.')
                runner.subprocess.Popen=orphan
            def interrupted(job,*,attempt_id):
                if mode=='active_hold':
                    response.write_text(json.dumps({'active':True,'attempt':attempt_id}))
                    deadline=time.monotonic()+10
                    while not response.with_suffix('.release').exists() and time.monotonic()<deadline:
                        time.sleep(0.02)
                if mode=='claim_crash':
                    folder=storage.root/'jobs'/attempt_id
                    folder.mkdir();(folder/'partial.tmp').write_bytes(b'partial')
                    os._exit(37)
                result=original(job,attempt_id=attempt_id)
                if mode=='before_commit_crash':os._exit(37)
                return result
            executor._execute=interrupted
            manager.run(identity)
        elif mode=='run':
            result=manager.run(identity)
            response.write_text(json.dumps({'success':result.success,'attempt':result.job_id}))
        elif mode=='slot':
            with worker_slot(storage.root,1,time.monotonic()+10) as slot:
                entered=time.monotonic()
                # Real raster inspection under the same kernel admission primitive.
                from backend.app.geospatial.validation import inspect_raster
                assert inspect_raster(config['source']).valid
                time.sleep(0.25)
                left=time.monotonic()
            response.write_text(json.dumps({'enter':entered,'leave':left,'slot':slot}))
        elif mode in ('reserve','reserve_crash'):
            with FileLock(storage.root,'stage-'+identity).held():
                with storage.state.transaction() as db:
                    storage.state.reserve(db,identity,40*1024**2,['temporary/'+identity,'inputs/'+identity],identity,'stage')
                response.write_text(json.dumps({'reserved':True}))
                if mode=='reserve_crash':os._exit(37)
                gate=response.with_suffix('.release')
                deadline=time.monotonic()+10
                while not gate.exists() and time.monotonic()<deadline:time.sleep(0.02)
                with storage.state.transaction() as db:storage.state.release(db,identity)
        elif mode=='owner':
            with FileLock(storage.root,'owner-'+identity).held():
                response.write_text(json.dumps({'held':True}))
                time.sleep(10)
        else:raise ValueError('Unknown test mode.')
    except PipelineError as exc:
        response.write_text(json.dumps({'error':exc.code}))


if __name__=='__main__':main()
