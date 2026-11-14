"""Synthetic operational fixtures; no real satellite data or analysis claims."""
import errno
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from backend.app.pipeline.storage import Storage
from backend.app.pipeline.jobs import JobExecutor
from backend.app.pipeline.files import PipelineError, canonical, load_signing_key
from backend.app.pipeline.locks import FileLock
from backend.app.pipeline.security import deployment_audit
from backend.app.schemas.pipeline import Budgets, Job
from backend.app.schemas.operations import OperationalPolicy


@pytest.fixture
def environment(tmp_path):
    source=tmp_path/'synthetic.tif'
    with rasterio.open(source,'w',driver='GTiff',width=4,height=4,count=1,dtype='uint16',
                       crs='EPSG:32643',transform=from_origin(500000,2000000,10,10)) as raster:
        raster.write(np.arange(16,dtype='uint16').reshape(1,4,4))
    key_file=tmp_path/'ephemeral.key';key_file.write_bytes(secrets.token_bytes(32))
    budgets=Budgets(max_input_bytes=4*1024**2,max_output_bytes=8*1024**2,max_manifest_bytes=256*1024,timeout_seconds=15)
    operations=OperationalPolicy(aggregate_bytes=64*1024**2,control_reserve_bytes=256*1024,
                                 max_attempts=2,retention_seconds=60,lock_timeout_seconds=2)
    storage=Storage(tmp_path/'managed',manifest_key=load_signing_key(key_file),budgets=budgets,operations=operations)
    image=storage.stage(source)
    executor=JobExecutor(storage)
    config=tmp_path/'config.json'
    config.write_bytes(canonical({'root':str(storage.root),'key_file':str(key_file),'source':str(source),
                                 'budgets':budgets.model_dump(),'operations':operations.model_dump()}))
    return storage,executor,image,config,source,key_file


def launch(config,mode,identity,response):
    return subprocess.Popen([sys.executable,str(Path(__file__).with_name('operational_process.py')),
                             str(config),mode,identity,str(response)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                             creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)


def finish(process,expected=0):
    out,err=process.communicate(timeout=25)
    assert process.returncode==expected,(process.returncode,out.decode(errors='replace'),err.decode(errors='replace'))


def wait_file(path,process):
    deadline=time.monotonic()+10
    while not path.exists() and time.monotonic()<deadline:
        if process.poll() is not None:break
        time.sleep(0.02)
    assert path.exists(), 'Child did not publish its synchronization marker.'
    return json.loads(path.read_text())


def submit(env):
    storage,executor,image,*_=env
    return executor.lifecycle.submit(Job(operation='inspect',image_ids=[image.image_id]))


def test_durable_job_restart_and_idempotent_execution(environment):
    s,e,m,config,_,key=environment
    job_id=submit(environment)
    assert e.lifecycle.get(job_id).lifecycle=='queued'
    restarted=Storage(s.root,manifest_key=load_signing_key(key),budgets=s.budgets,operations=s.operations)
    manager=JobExecutor(restarted).lifecycle
    result=manager.run(job_id)
    assert result.success and manager.get(job_id).lifecycle=='completed'
    assert manager.run(job_id).job_id==result.job_id
    assert len(manager.get(job_id).attempts)==1
    assert not manager.recover()


@pytest.mark.parametrize('mode',['claim_crash','publication_crash','before_commit_crash','worker_parent_crash'])
def test_real_process_stop_recovery(environment,tmp_path,mode):
    s,e,*_=environment
    job_id=submit(environment)
    process=launch(environment[3],mode,job_id,tmp_path/'child.json')
    finish(process,37)
    assert e.lifecycle.get(job_id).lifecycle=='active'
    attempt=e.lifecycle.get(job_id).attempts[-1]
    with pytest.raises(PipelineError,match='not a finalized'):e.verify(attempt)
    deadline=time.monotonic()+20
    while time.monotonic()<deadline:
        decisions=e.lifecycle.recover()
        if e.lifecycle.get(job_id).lifecycle!='active':break
        time.sleep(0.05)
    expected='completed' if mode=='before_commit_crash' else 'interrupted'
    record=e.lifecycle.get(job_id)
    assert record.lifecycle==expected,decisions
    assert s.state.snapshot()['reservations']==0
    assert not e.lifecycle.recover()
    if expected=='completed':
        result=e.lifecycle.run(job_id)
        assert result.success and len(record.attempts)==1
    else:
        assert not (s.root/'jobs'/attempt).exists()
        e.lifecycle.retry(job_id)
        result=e.lifecycle.run(job_id)
        assert result.success and len(e.lifecycle.get(job_id).attempts)==2 and result.job_id!=attempt


def test_two_independent_processes_same_job_finalize_once(environment,tmp_path):
    s,e,*_=environment
    job_id=submit(environment)
    responses=[tmp_path/f'run{i}.json' for i in range(2)]
    children=[launch(environment[3],'run',job_id,path) for path in responses]
    for child in children:finish(child)
    results=[json.loads(p.read_text()) for p in responses]
    assert all(r.get('success') for r in results),results
    assert results[0]['attempt']==results[1]['attempt']
    assert len(e.lifecycle.get(job_id).attempts)==1
    assert len(list((s.root/'jobs').iterdir()))==1


def test_independent_process_worker_slots_do_not_overlap(environment,tmp_path):
    responses=[tmp_path/f'slot{i}.json' for i in range(2)]
    children=[launch(environment[3],'slot',uuid.uuid4().hex,path) for path in responses]
    for child in children:finish(child)
    intervals=sorted([json.loads(p.read_text()) for p in responses],key=lambda r:r['enter'])
    assert intervals[0]['leave']<=intervals[1]['enter']
    assert all(r['slot']==0 for r in intervals)


def test_owner_death_releases_kernel_lock(environment,tmp_path):
    s,e,*_=environment
    job_id=submit(environment)
    marker=tmp_path/'owner.json'
    child=launch(environment[3],'owner',job_id,marker)
    try:
        wait_file(marker,child)
        contender=FileLock(s.root,'owner-'+job_id)
        assert not contender.acquire()
    finally:
        child.kill();child.wait(timeout=5)
    # Kernel release can finish shortly after process termination is observed;
    # success still requires the OS lock, never a time-based stale takeover.
    assert contender.acquire(timeout=2)
    contender.release()
    assert e.lifecycle.run(job_id).success


def test_transactional_reservation_race(environment,tmp_path):
    s,*_=environment
    responses=[tmp_path/f'reservation{i}.json' for i in range(2)]
    children=[launch(environment[3],'reserve',uuid.uuid4().hex,path) for path in responses]
    try:
        results=[wait_file(path,child) for path,child in zip(responses,children)]
        assert sum(r.get('reserved',False) for r in results)==1,results
        assert sum(r.get('error')=='AGGREGATE_QUOTA' for r in results)==1
    finally:
        for response in responses:response.with_suffix('.release').touch()
        for child in children:finish(child)
    assert s.state.snapshot()['reservations']==0


def test_abandoned_staging_reservation_recovered(environment,tmp_path):
    s,e,*_=environment
    identity=uuid.uuid4().hex
    child=launch(environment[3],'reserve_crash',identity,tmp_path/'reserve.json')
    finish(child,37)
    folder=s.root/'temporary'/identity;folder.mkdir();(folder/'partial.tmp').write_bytes(b'partial')
    assert s.state.snapshot()['reservations']==1
    assert e.lifecycle.recover()[0]['decision']=='staging_reconciled'
    assert not folder.exists() and s.state.snapshot()['reservations']==0


def test_unexpected_usage_blocks_admission_without_deletion(environment):
    s,e,*_=environment
    unrelated=s.root/'operator-owned.bin'
    with unrelated.open('wb') as stream:stream.truncate(s.operations.aggregate_bytes)
    with pytest.raises(PipelineError,match='quota'):submit(environment)
    assert unrelated.exists()


def test_corrupt_sqlite_record_fails_closed(environment):
    s,e,*_=environment
    identity=submit(environment)
    with sqlite3.connect(s.state.db) as db:
        db.execute('UPDATE records SET payload=? WHERE name=?',(b'{}','job:'+identity))
    with pytest.raises(PipelineError,match='authentication'):e.lifecycle.get(identity)
    with pytest.raises(PipelineError):e.lifecycle.run(identity)
    assert not list((s.root/'jobs').iterdir())


def test_invalid_manifest_recovery_never_succeeds(environment,tmp_path):
    s,e,*_=environment
    identity=submit(environment)
    child=launch(environment[3],'before_commit_crash',identity,tmp_path/'result.json');finish(child,37)
    attempt=e.lifecycle.get(identity).attempts[-1]
    path=s.root/'jobs'/attempt/'manifest.json'
    value=json.loads(path.read_text());value['hmac_sha256']='0'*64;path.write_text(json.dumps(value))
    decisions=e.lifecycle.recover()
    assert decisions[0]['decision']=='refused' and decisions[0]['code']=='MANIFEST_INTEGRITY'
    assert e.lifecycle.get(identity).lifecycle=='active'
    assert s.state.snapshot()['reservations']==1


def test_unsupported_state_version_rejected(environment):
    s,*_=environment
    with sqlite3.connect(s.state.db) as db:db.execute('PRAGMA user_version=999')
    with pytest.raises(PipelineError,match='version'):s.state.snapshot()


def test_state_disk_full_rolls_back_preserving_input(environment,monkeypatch):
    s,e,m,*_=environment
    original=s.state.put
    def full(db,name,value):
        if name.startswith('job:'):raise sqlite3.OperationalError('database or disk is full')
        return original(db,name,value)
    monkeypatch.setattr(s.state,'put',full)
    with pytest.raises(PipelineError,match='transaction'):submit(environment)
    assert s.load(m.image_id)[0].sha256==m.sha256
    with s.state.transaction() as db:assert not s.state.records(db,'job:')


def test_cancel_and_bounded_retry(environment,tmp_path):
    s,e,*_=environment
    cancelled=submit(environment)
    assert e.lifecycle.cancel(cancelled).lifecycle=='cancelled'
    with pytest.raises(PipelineError):e.lifecycle.run(cancelled)
    assert e.lifecycle.cancel(cancelled).lifecycle=='cancelled'
    identity=submit(environment)
    for count in range(2):
        child=launch(environment[3],'claim_crash',identity,tmp_path/f'crash{count}.json');finish(child,37)
        e.lifecycle.recover()
        if count==0:e.lifecycle.retry(identity)
    with pytest.raises(PipelineError,match='limit'):e.lifecycle.retry(identity)
    assert s.state.snapshot()['reservations']==0


def test_retention_dryrun_expiry_cleanup_and_audit(environment):
    s,e,m,_,source,_=environment
    unrelated=s.root/'unrelated.txt';unrelated.write_text('keep')
    identity=submit(environment);result=e.lifecycle.run(identity)
    before=s.state.snapshot()['physical_bytes']
    assert not e.lifecycle.retention(at=time.time())
    preview=e.lifecycle.retention(dry_run=True,at=time.time()+61)
    assert preview[0]['action']=='eligible' and e.verify(result.job_id).success
    removed=e.lifecycle.retention(dry_run=False,at=time.time()+61)
    assert removed[0]['action']=='removed' and e.lifecycle.get(identity).lifecycle=='retired'
    assert not e.lifecycle.retention(dry_run=False,at=time.time()+61)
    assert source.exists() and unrelated.read_text()=='keep' and s.load(m.image_id)[0]==m
    with s.state.transaction() as db:
        assert any(v['action']=='retention_removed' for _,v in s.state.records(db,'event:'))
    assert not (s.root/'jobs'/result.job_id).exists()


def test_active_claim_protected_from_retention(environment,tmp_path):
    s,e,*_=environment
    identity=submit(environment)
    marker=tmp_path/'owner.json';child=launch(environment[3],'owner',identity,marker)
    try:
        wait_file(marker,child)
        assert not e.lifecycle.retention(dry_run=False,at=time.time()+1000)
    finally:child.kill();child.wait(timeout=5)
    assert e.lifecycle.get(identity).lifecycle=='queued'


def test_retention_tampered_outputs_refused(environment):
    s,e,*_=environment
    identity=submit(environment);result=e.lifecycle.run(identity)
    path=s.root/'jobs'/result.job_id/'manifest.json'
    path.write_text('{}')
    actions=e.lifecycle.retention(dry_run=False,at=time.time()+61)
    assert actions[0]['action']=='refused' and path.exists()


def test_security_audit_missing_key_and_invalid_location(tmp_path):
    audit=deployment_audit(tmp_path/'missing-root',tmp_path/'missing.key')
    assert not audit['public_ready']
    assert audit['checks']['storage_path']['status']=='BLOCKED'
    assert audit['checks']['signing_key']['status']=='BLOCKED'
    assert audit['checks']['secret_exposure']['status']=='UNVERIFIED'


def test_security_audit_no_secret_leak_and_no_isolation_claim(environment):
    s,_,_,_,_,key=environment
    audit=deployment_audit(s.root,key)
    raw=json.dumps(audit)
    assert key.read_bytes().hex() not in raw and str(key) not in raw
    assert audit['checks']['isolation']['status']=='BLOCKED' and not audit['public_ready']
    assert audit['checks']['storage_permissions']['status'] in ('BLOCKED','UNVERIFIED','VERIFIED')
    if os.name=='nt':assert audit['checks']['storage_permissions']['status']!='VERIFIED'


def test_audit_detects_configured_key_exposure_without_echo(environment):
    s,_,_,_,_,key=environment
    (s.root/'leaked.log').write_text(key.read_bytes().hex())
    audit=deployment_audit(s.root,key)
    assert audit['checks']['secret_exposure']['status']=='BLOCKED'
    assert key.read_bytes().hex() not in json.dumps(audit)


def test_policy_mismatch_between_process_configurations_rejected(environment):
    s,*_=environment
    other=Storage(s.root,manifest_key=s.key,budgets=s.budgets,operations=s.operations.model_copy(update={'max_attempts':3}))
    with pytest.raises(PipelineError,match='same operational'):other.state


def test_legacy_signed_artifacts_preserved(environment,tmp_path):
    s,e,m,*_=environment
    result=e.execute(Job(operation='inspect',image_ids=[m.image_id]))
    legacy=tmp_path/'legacy';legacy.mkdir()
    shutil.copytree(s.root/'inputs',legacy/'inputs')
    shutil.copytree(s.root/'jobs',legacy/'jobs')
    old=Storage(legacy,manifest_key=s.key,budgets=s.budgets,operations=s.operations)
    assert old.load(m.image_id)[0]==m
    assert JobExecutor(old).verify(result.job_id)==result
    assert not JobExecutor(old).lifecycle.retention(dry_run=False,at=time.time()+999)
    assert (legacy/'jobs'/result.job_id).exists()


def test_exact_quota_boundary_and_release(environment):
    s,*_=environment
    identity=uuid.uuid4().hex
    with s.state.transaction() as db:
        available=s.operations.aggregate_bytes-s.state.accounting(db)['admitted_bytes']
        s.state.reserve(db,identity,available,['temporary/'+identity,'inputs/'+identity],identity,'stage')
    assert s.state.snapshot()['admitted_bytes']==s.operations.aggregate_bytes
    other=uuid.uuid4().hex
    with pytest.raises(PipelineError,match='quota'):
        with s.state.transaction() as db:
            s.state.reserve(db,other,1,['temporary/'+other,'inputs/'+other],other,'stage')
    with s.state.transaction() as db:s.state.release(db,identity)
    assert s.state.snapshot()['reserved_remaining_bytes']==0


def test_live_active_job_not_retained(environment,tmp_path):
    s,e,*_=environment
    identity=submit(environment)
    marker=tmp_path/'active.json';child=launch(environment[3],'active_hold',identity,marker)
    try:
        wait_file(marker,child)
        assert e.lifecycle.get(identity).lifecycle=='active'
        assert s.state.snapshot()['reservations']==1
        assert not e.lifecycle.retention(dry_run=False,at=time.time()+1000)
        decisions=e.lifecycle.recover()
        assert decisions[0]['decision']=='active_owner'
    finally:
        marker.with_suffix('.release').touch();finish(child)
    assert e.lifecycle.get(identity).lifecycle=='completed'


def test_retention_preserves_unlisted_user_file(environment):
    s,e,*_=environment
    identity=submit(environment);result=e.lifecycle.run(identity)
    unrelated=s.root/'jobs'/result.job_id/'user-note.txt';unrelated.write_text('keep me')
    assert e.lifecycle.retention(dry_run=False,at=time.time()+61)[0]['action']=='refused'
    assert unrelated.read_text()=='keep me' and e.verify(result.job_id).success


def test_retention_interruption_resumes_from_signed_inventory(environment,monkeypatch):
    import backend.app.pipeline.lifecycle as module
    s,e,*_=environment
    identity=submit(environment);result=e.lifecycle.run(identity)
    original=module.remove_owned
    def partial(root,folder):
        (folder/'manifest.json').unlink()
        raise SystemExit('injected process-stop boundary during deletion')
    monkeypatch.setattr(module,'remove_owned',partial)
    with pytest.raises(SystemExit):e.lifecycle.retention(dry_run=False,at=time.time()+61)
    assert e.lifecycle.get(identity).lifecycle=='retiring'
    monkeypatch.setattr(module,'remove_owned',original)
    restarted=Storage(s.root,manifest_key=s.key,budgets=s.budgets,operations=s.operations)
    actions=JobExecutor(restarted).lifecycle.retention(dry_run=False)
    assert actions[0]['action']=='removed' and e.lifecycle.get(identity).lifecycle=='retired'
    assert not (s.root/'jobs'/result.job_id).exists()


def test_failed_jobs_retained_safely(environment):
    s,e,*_=environment
    identity=e.lifecycle.submit(Job(operation='inspect',image_ids=['0'*32]))
    result=e.lifecycle.run(identity)
    assert not result.success and e.lifecycle.get(identity).lifecycle=='failed'
    assert s.state.snapshot()['reservations']==0
    assert e.lifecycle.retention(dry_run=False,at=time.time()+61)[0]['action']=='removed'


def test_completed_job_intact_after_other_recovery(environment,tmp_path):
    s,e,*_=environment
    completed=submit(environment);result=e.lifecycle.run(completed)
    interrupted=submit(environment)
    child=launch(environment[3],'claim_crash',interrupted,tmp_path/'crash.json');finish(child,37)
    e.lifecycle.recover()
    assert e.verify(result.job_id)==result and e.lifecycle.get(completed).lifecycle=='completed'


def test_job_capacity_released_by_explicit_retention(environment,tmp_path):
    s,_,m,*_=environment
    small=Storage(tmp_path/'small',manifest_key=s.key,budgets=s.budgets,
                  operations=s.operations.model_copy(update={'max_retained_jobs':1}))
    e=JobExecutor(small)
    first=e.lifecycle.submit(Job(operation='inspect',image_ids=[m.image_id]))
    with pytest.raises(PipelineError,match='capacity'):e.lifecycle.submit(Job(operation='inspect',image_ids=[m.image_id]))
    e.lifecycle.cancel(first)
    e.lifecycle.retention(dry_run=False,at=time.time()+61)
    assert e.lifecycle.submit(Job(operation='inspect',image_ids=[m.image_id]))!=first


def test_signed_but_inconsistent_state_rejected(environment):
    s,e,*_=environment
    identity=submit(environment)
    with s.state.transaction() as db:
        record=s.state.get(db,'job:'+identity);record['lifecycle']='active'
        s.state.put(db,'job:'+identity,record)
    with pytest.raises(PipelineError,match='lacks an attempt'):e.lifecycle.get(identity)


def test_reservation_paths_cannot_escape(environment):
    s,*_=environment
    identity=uuid.uuid4().hex
    with pytest.raises(PipelineError):
        with s.state.transaction() as db:s.state.reserve(db,identity,1024,['../outside'],identity,'stage')
    assert s.state.snapshot()['reservations']==0


def test_retention_junction_rejected(environment,tmp_path):
    s,e,*_=environment
    identity=submit(environment);result=e.lifecycle.run(identity)
    target=tmp_path/'outside';target.mkdir();(target/'keep.txt').write_text('keep')
    link=s.root/'jobs'/result.job_id/'redirect'
    try:link.symlink_to(target,target_is_directory=True)
    except OSError:
        if os.name!='nt':raise
        env=os.environ.copy();env.update(SATQUERY_TEST_LINK=str(link),SATQUERY_TEST_TARGET=str(target))
        made=subprocess.run(['powershell','-NoProfile','-Command',
            'New-Item -ItemType Junction -Path $env:SATQUERY_TEST_LINK -Target $env:SATQUERY_TEST_TARGET'],
            env=env,capture_output=True,text=True)
        assert made.returncode==0,made.stderr
    try:
        assert e.lifecycle.retention(dry_run=False,at=time.time()+61)[0]['action']=='refused'
        assert (target/'keep.txt').read_text()=='keep'
    finally:
        if link.is_symlink():link.unlink()
        else:os.rmdir(link)


def test_security_unverifiable_permissions_never_promoted(environment,monkeypatch):
    import backend.app.pipeline.security as security
    s,_,_,_,_,key=environment
    monkeypatch.setattr(security,'permission_observation',lambda *a,**k:{'status':'UNVERIFIED','detail':'fixture unsupported ACL API'})
    audit=security.deployment_audit(s.root,key)
    assert audit['checks']['storage_permissions']['status']=='UNVERIFIED'
    assert audit['checks']['key_permissions']['status']=='UNVERIFIED'
    assert not audit['public_ready']


def test_security_broad_windows_acl_flagged(environment,monkeypatch):
    import backend.app.pipeline.security as security
    from types import SimpleNamespace
    if os.name=='nt':
        observed={'rules':[{'sid':'S-1-1-0','allow':True,'rights':1}]}
        monkeypatch.setattr(security.subprocess,'run',lambda *a,**k:SimpleNamespace(returncode=0,stdout=json.dumps(observed)))
        assert security.permission_observation(environment[5],secret=True)['status']=='BLOCKED'
    else:
        environment[5].chmod(0o644)
        assert security.permission_observation(environment[5],secret=True)['status']=='BLOCKED'


def test_audit_key_inside_root_and_bounded_scan(environment):
    s,_,_,_,_,key=environment
    inside_key=s.root/'misconfigured.key';inside_key.write_bytes(key.read_bytes())
    audit=deployment_audit(s.root,inside_key,scan_limit=0)
    assert audit['checks']['key_location']['status']=='BLOCKED'
    assert audit['checks']['secret_exposure']['status']=='UNVERIFIED'


def test_missing_database_does_not_silently_reinitialize(environment):
    s,e,*_=environment
    identity=submit(environment)
    s.state.db.unlink()
    reopened=Storage(s.root,manifest_key=s.key,budgets=s.budgets,operations=s.operations)
    with pytest.raises(PipelineError,match='missing/empty'):reopened.state
    assert (s.root/'.control/state-format.json').exists()


def test_deleted_job_record_detected_by_recovery_catalog(environment):
    s,e,*_=environment
    identity=submit(environment)
    with sqlite3.connect(s.state.db) as db:db.execute('DELETE FROM records WHERE name=?',('job:'+identity,))
    with pytest.raises(PipelineError,match='missing'):e.lifecycle.recover()


def test_deleted_attempt_cannot_fall_back_to_legacy_verification(environment):
    s,e,*_=environment
    identity=submit(environment);result=e.lifecycle.run(identity)
    with sqlite3.connect(s.state.db) as db:db.execute('DELETE FROM records WHERE name=?',('attempt:'+result.job_id,))
    # A signed logical job still identifies this as managed, not a legacy result.
    with pytest.raises(PipelineError):e.verify(result.job_id)
