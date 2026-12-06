"""Real raster execution with controlled overlap; no model/prediction doubles."""
from concurrent.futures import ThreadPoolExecutor
import threading
import time
from test_operations import environment, submit


def test_duplicate_run_waits_past_control_lock_without_new_attempt(environment,monkeypatch):
    storage,executor,*_=environment
    identity=submit(environment)
    started=threading.Event();release=threading.Event();calls=[]
    original=executor._execute

    def delayed(job,*,attempt_id):
        calls.append(attempt_id);started.set()
        assert release.wait(timeout=10),'Test release was not delivered'
        return original(job,attempt_id=attempt_id)

    monkeypatch.setattr(executor,'_execute',delayed)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first=pool.submit(executor.lifecycle.run,identity)
        assert started.wait(timeout=10)
        second=pool.submit(executor.lifecycle.run,identity)
        try:
            # Reproduce the former BUSY failure deterministically, even on fast CPUs.
            time.sleep(storage.operations.lock_timeout_seconds+0.3)
            assert not second.done(),'Duplicate caller abandoned the running attempt'
        finally:release.set()
        a=first.result(timeout=20);b=second.result(timeout=20)
    assert a.success and b.success and a.job_id==b.job_id
    assert calls==[a.job_id]
    assert executor.lifecycle.get(identity).attempts==[a.job_id]
    assert len(list((storage.root/'jobs').iterdir()))==1
