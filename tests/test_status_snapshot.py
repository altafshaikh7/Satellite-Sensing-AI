"""Status reads should not contend for a writer reservation."""
from test_operations import environment, submit
from backend.app.service import AnalysisService


def test_poll_during_write_reservation(environment):
    storage, executor, *_ = environment
    job_id = submit(environment)
    service = AnalysisService(storage)
    with storage.state.transaction() as db:
        storage.state.put(db, 'analysis:'+job_id, {'jobs':[job_id]})
    with storage.state.transaction() as db:
        storage.state.put(db, 'analysis:'+job_id, {'jobs':[]})
        # Poll a separate connection. Only the authenticated committed view is visible.
        assert service.record('analysis', job_id) == {'jobs':[job_id]}
        assert executor.lifecycle.get(job_id).lifecycle == 'queued'
    assert service.record('analysis', job_id) == {'jobs':[]}
