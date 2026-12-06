"""Deletion tests use only newly created synthetic rasters/private temporary stores."""
import os
import pytest
from test_application import application, raster_bytes, upload
from test_local_sessions import local, launch, HEADERS
from backend.app.pipeline.files import PipelineError
from backend.app.service import AnalysisService
import backend.app.image_management as management


def test_delete_owned_upload_preserves_other_assets_and_audit(application,raster_bytes):
    app,c,headers=application;h=headers[0]
    first=upload(c,h,raster_bytes);second=upload(c,h,raster_bytes)
    service=app.state.service_for('alice');directory=service.storage.input_directory(first)
    response=c.delete('/api/images/'+first,headers=h)
    assert response.status_code==200 and response.json()['status']=='deleted'
    assert not directory.exists()
    assert [a['image_id'] for a in c.get('/api/images',headers=h).json()]==[second]
    assert c.get('/api/images/'+second+'/download',headers=h).content==raster_bytes
    assert c.delete('/api/images/'+first,headers=h).json()['already_deleted'] is True
    with service.storage.state.transaction() as db:
        record=service.storage.state.get(db,'image-deletion:'+first)
        assert record['status']=='deleted' and len(record['sha256'])==64
        assert not db.execute('SELECT 1 FROM records WHERE name=?',('asset:'+first,)).fetchone()
        events=service.storage.state.records(db,'event:')
        assert any(r.get('action')=='image_deleted' for _,r in events)
    for suffix in ('','/preview','/download'):
        assert c.get('/api/images/'+first+suffix,headers=h).json()['error']['code']=='IMAGE_DELETED'
    assert c.post('/api/plans',headers=h,json={'question':'What is visible?','image_ids':[first]}).json()['error']['code']=='IMAGE_DELETED'
    assert c.post('/api/operations/plan',headers=h,json={'operation':'inspect','image_ids':[first]}).json()['error']['code']=='IMAGE_DELETED'
    with pytest.raises(PipelineError,match='[Dd]eleted'):
        service.executor.lifecycle.submit({'operation':'inspect','image_ids':[first]})


def test_delete_requires_owner_auth_and_safe_id(application,raster_bytes):
    app,c,h=application;identity=upload(c,h[0],raster_bytes)
    assert c.delete('/api/images/'+identity).status_code==401
    assert c.delete('/api/images/'+identity,headers=h[1]).status_code==404
    assert c.delete('/api/images/'+identity,headers={**h[0],'Origin':'https://attacker.invalid'}).status_code==403
    for bad in ('..%5C..%5Ccheckpoint','C%3A%5Cweights','a'*32,'..%2Fmodels%2Ffile'):
        assert c.delete('/api/images/'+bad,headers=h[0]).status_code in (404,405)
    assert app.state.service_for('alice').image(identity)[0].image_id==identity
    assert c.get('/api/images/deletions',headers=h[1]).json()==[]


def test_cookie_delete_requires_csrf_header(local,raster_bytes):
    app,c,_=local;launch(app,c);identity=upload(c,HEADERS,raster_bytes)
    assert c.delete('/api/images/'+identity).status_code==403
    assert c.delete('/api/images/'+identity,headers={'origin':'https://evil.invalid','x-satquery-request':'1'}).status_code==403
    assert c.delete('/api/images/'+identity,headers=HEADERS).status_code==200


@pytest.mark.parametrize('reference',['blocked_plan','ready_plan','preview','queued_job','cancelled_job'])
def test_retained_references_prevent_deletion(application,raster_bytes,reference):
    app,c,h=application;identity=upload(c,h[0],raster_bytes);service=app.state.service_for('alice')
    if reference.endswith('plan'):
        p=service.plan({'question':'What is visible?' if reference=='blocked_plan' else 'Inspect metadata','image_ids':[identity]})
        assert p['status']==('blocked' if reference=='blocked_plan' else 'ready')
    elif reference=='preview':
        assert c.get('/api/images/'+identity+'/preview',headers=h[0]).status_code==200
    else:
        job=service.executor.lifecycle.submit({'operation':'inspect','image_ids':[identity]})
        if reference=='cancelled_job':service.executor.lifecycle.cancel(job)
    response=c.delete('/api/images/'+identity,headers=h[0])
    assert response.status_code==409 and response.json()['error']['code']=='IMAGE_REFERENCED'
    assert service.image(identity)[1].exists()
    assert c.get('/api/images/deletions',headers=h[0]).json()==[]


def test_partial_removal_is_inaccessible_and_retryable_after_restart(application,raster_bytes,monkeypatch):
    app,c,h=application;identity=upload(c,h[0],raster_bytes);s=app.state.service_for('alice');original=management.remove_owned
    def interrupted(root,folder):
        # A newly staged fixture only: simulate cleanup of the data, then failure.
        path=s.storage.load(identity)[1];path.chmod(0o600);path.unlink();raise PermissionError('test sharing violation')
    monkeypatch.setattr(management,'remove_owned',interrupted)
    response=c.delete('/api/images/'+identity,headers=h[0])
    assert response.status_code==409 and response.json()['error']['code']=='IMAGE_DELETE_PENDING'
    assert c.get('/api/images',headers=h[0]).json()==[]
    assert c.get('/api/images/deletions',headers=h[0]).json()==[{'image_id':identity,'status':'deleting'}]
    assert c.get('/api/images/'+identity,headers=h[0]).json()['error']['code']=='IMAGE_DELETED'
    monkeypatch.setattr(management,'remove_owned',original)
    restarted=AnalysisService(s.storage)
    assert restarted.delete_image(identity)['status']=='deleted'
    assert not s.storage.input_directory(identity).exists()
    assert c.get('/api/images/deletions',headers=h[0]).json()==[]


def test_finalize_commit_failure_can_be_retried(application,raster_bytes,monkeypatch):
    app,c,h=application;identity=upload(c,h[0],raster_bytes);s=app.state.service_for('alice');put=s.storage.state.put
    def fail_final(db,name,value):
        if name=='image-deletion:'+identity and value.get('status')=='deleted':raise OSError('simulated commit failure')
        return put(db,name,value)
    monkeypatch.setattr(s.storage.state,'put',fail_final)
    with pytest.raises(OSError):s.delete_image(identity)
    assert not s.storage.input_directory(identity).exists()
    with pytest.raises(PipelineError):s.image(identity)
    monkeypatch.setattr(s.storage.state,'put',put)
    assert s.delete_image(identity)['status']=='deleted'


def test_tampered_tombstone_refused(application,raster_bytes):
    app,c,h=application;identity=upload(c,h[0],raster_bytes);s=app.state.service_for('alice')
    assert s.delete_image(identity)['status']=='deleted'
    with s.storage.state.transaction() as db:db.execute('UPDATE records SET payload=? WHERE name=?',(b'{}','image-deletion:'+identity))
    assert c.delete('/api/images/'+identity,headers=h[0]).json()['error']['code']=='STATE_INTEGRITY'


def test_hardlink_inside_upload_refused_without_touching_target(application,raster_bytes,tmp_path):
    app,c,h=application;identity=upload(c,h[0],raster_bytes);s=app.state.service_for('alice')
    target=tmp_path/'untouched-model-standin';target.write_bytes(b'protected synthetic target')
    os.link(target,s.storage.input_directory(identity)/'redirected')
    response=c.delete('/api/images/'+identity,headers=h[0])
    assert response.status_code==409 and response.json()['error']['code']=='UNSAFE_PATH'
    assert target.read_bytes()==b'protected synthetic target'


@pytest.mark.parametrize('operation',['query','raster'])
def test_delete_between_plan_read_and_publication_blocks_plan(application,raster_bytes,monkeypatch,operation):
    app,c,h=application;identity=upload(c,h[0],raster_bytes);s=app.state.service_for('alice');read=s.image
    def read_then_delete(image_id):
        result=read(image_id);s.delete_image(image_id);return result
    monkeypatch.setattr(s,'image',read_then_delete)
    with pytest.raises(PipelineError,match='[Dd]eleted'):
        if operation=='query':s.plan({'question':'Inspect metadata','image_ids':[identity]})
        else:s.plan_operation({'operation':'inspect','image_ids':[identity]})
    with s.storage.state.transaction() as db:assert not s.storage.state.records(db,'plan:')


def test_concurrent_delete_is_idempotent(application,raster_bytes):
    from concurrent.futures import ThreadPoolExecutor
    app,c,h=application;identity=upload(c,h[0],raster_bytes);s=app.state.service_for('alice')
    with ThreadPoolExecutor(max_workers=2) as pool:
        replies=list(pool.map(s.delete_image,[identity,identity]))
    assert all(r['status']=='deleted' for r in replies)
    assert sorted(r['already_deleted'] for r in replies)==[False,True]


def test_symlink_or_junction_cannot_redirect_deletion(application,raster_bytes,tmp_path):
    import subprocess
    app,c,h=application;identity=upload(c,h[0],raster_bytes);s=app.state.service_for('alice')
    target=tmp_path/'protected-fixture';target.mkdir();(target/'marker').write_bytes(b'keep')
    link=s.storage.input_directory(identity)/'redirect'
    try:link.symlink_to(target,target_is_directory=True)
    except OSError:
        if os.name!='nt':raise
        env={**os.environ,'SATQUERY_TEST_LINK':str(link),'SATQUERY_TEST_TARGET':str(target)}
        result=subprocess.run(['powershell','-NoProfile','-Command',
            'New-Item -ItemType Junction -Path $env:SATQUERY_TEST_LINK -Target $env:SATQUERY_TEST_TARGET'],env=env,capture_output=True,text=True)
        assert result.returncode==0,result.stderr
    try:
        response=c.delete('/api/images/'+identity,headers=h[0])
        assert response.status_code==409 and response.json()['error']['code']=='UNSAFE_PATH'
        assert (target/'marker').read_bytes()==b'keep'
    finally:
        # Remove only this newly created test link, never its target/tree.
        if link.is_symlink():link.unlink()
        else:os.rmdir(link)


def test_worker_admission_rejected_during_pending_cleanup(application,raster_bytes,monkeypatch):
    app,c,h=application;identity=upload(c,h[0],raster_bytes);s=app.state.service_for('alice');original=management.remove_owned
    def attempt_submission(root,directory):
        with pytest.raises(PipelineError) as error:s.executor.lifecycle.submit({'operation':'inspect','image_ids':[identity]})
        assert error.value.code=='IMAGE_DELETED'
        return original(root,directory)
    monkeypatch.setattr(management,'remove_owned',attempt_submission)
    assert s.delete_image(identity)['status']=='deleted'


def test_intent_commit_failure_preserves_source(application,raster_bytes,monkeypatch):
    app,c,h=application;identity=upload(c,h[0],raster_bytes);s=app.state.service_for('alice');put=s.storage.state.put
    def fail_intent(db,name,value):
        if name=='image-deletion:'+identity:raise OSError('simulated intent failure')
        return put(db,name,value)
    monkeypatch.setattr(s.storage.state,'put',fail_intent)
    with pytest.raises(OSError):s.delete_image(identity)
    assert s.image(identity)[1].read_bytes()==raster_bytes
    with s.storage.state.transaction() as db:assert not s.storage.state.records(db,'image-deletion:')
