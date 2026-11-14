"""Synthetic software fixtures only. No satellite observations or AI results."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import secrets
from pathlib import Path
import stat
import subprocess
import time

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from pydantic import ValidationError

from backend.app.schemas.pipeline import Budgets, Job, InputManifest
from backend.app.schemas.raster import Declaration
from backend.app.schemas.alignment import ProductMetadata, TargetGrid
from backend.app.pipeline.storage import Storage
from backend.app.pipeline.jobs import JobExecutor
from backend.app.pipeline.files import PipelineError, digest, safe_path, load_signing_key

# Ephemeral key generated for this test process, never a production credential.
KEY = secrets.token_bytes(32)


@pytest.fixture
def source(tmp_path):
    path = tmp_path/'synthetic.tif'
    with rasterio.open(path, 'w', driver='GTiff', width=4, height=4, count=1,
                       dtype='uint16', crs='EPSG:32643', transform=from_origin(500000,2000000,10,10)) as dst:
        dst.write(np.arange(16,dtype='uint16').reshape(1,4,4))
        dst.set_band_description(1,'red')
        dst.update_tags(MODALITY='optical', ACQUISITION_DATE='2025-01-01')
    return path


@pytest.fixture
def storage(tmp_path):
    return Storage(tmp_path/'private', manifest_key=KEY)


def reproject_job(manifest, **overrides):
    m = manifest.file_metadata
    return Job(operation='reproject', image_ids=[manifest.image_id],
               grid=TargetGrid(crs=m.crs, transform=m.transform, width=m.width,height=m.height), **overrides)


def test_staging_snapshot_manifest_hash_and_unknowns(source,storage):
    original = source.read_bytes()
    info = source.stat()
    m = storage.stage(source)
    loaded, path = storage.load(m.image_id)
    assert source.read_bytes() == original and source.stat().st_mtime_ns == info.st_mtime_ns
    assert path != source and path.read_bytes() == original
    assert m.sha256 == hashlib.sha256(original).hexdigest() and m.file_bytes == len(original)
    assert m.original_filename_untrusted == 'synthetic.tif'
    assert m.file_metadata.width == 4 and m.file_metadata.count == 1
    assert m.file_metadata.bands[0].description == 'red'
    assert m.file_metadata.epsg == 32643 and m.file_metadata.acquisition_date == '2025-01-01'
    assert 'sensor' in m.unknown_fields and m.sensor.fields['sensor'].value is None
    assert loaded == m and m.schema_version == '1.0'
    assert InputManifest.model_validate_json(m.model_dump_json()) == m
    if os.name == 'nt':
        assert path.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY
    assert list((storage.root/'temporary').iterdir()) == []


def test_duplicates_are_distinct_snapshots(source,storage):
    a,b = storage.stage(source), storage.stage(source)
    assert a.image_id != b.image_id and a.relative_path != b.relative_path and a.sha256 == b.sha256
    assert storage.load(a.image_id)[1].exists() and storage.load(b.image_id)[1].exists()


def test_provenance_is_separate_and_hash_bound(source,tmp_path):
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    storage = Storage(tmp_path/'private',manifest_key=KEY,products={sha: ProductMetadata(sensor='operator-verified',provenance='fixture-ledger:1')})
    m = storage.stage(source, declaration=Declaration(sensor='user-claim',provenance='user'),unverified_information={'platform':'unverified'})
    assert m.file_metadata.declaration is None and not m.file_metadata.sensor_tags
    assert m.trusted_application_metadata.sensor == 'operator-verified'
    assert m.user_declaration.sensor == 'user-claim'
    assert m.sensor.fields['sensor'].source == 'trusted_product_metadata'
    assert m.sensor.alternatives['sensor'][1].source == 'user_declaration'
    assert m.unverified_information == {'platform':'unverified'} and m.sensor.warnings


def test_untrusted_verification_flag(source,storage):
    with pytest.raises(PipelineError,match='cannot assert'):
        storage.stage(source,declaration=Declaration(provenance='user',date_verified=True))


def test_oversize_precheck(source,tmp_path):
    storage=Storage(tmp_path/'private',manifest_key=KEY,budgets=Budgets(max_input_bytes=10))
    with pytest.raises(PipelineError,match='byte budget'):
        storage.stage(source)
    assert list((storage.root/'temporary').iterdir()) == []


def test_corrupt_input_cleanup(tmp_path,storage):
    bad=tmp_path/'bad.tif'; bad.write_bytes(b'II*\x00bad')
    with pytest.raises(PipelineError):
        storage.stage(bad)
    assert list((storage.root/'inputs').iterdir()) == []
    assert list((storage.root/'temporary').iterdir()) == []


@pytest.mark.parametrize('path',['../escape.tif','relative.tif','C:/safe/../escape.tif','C:/safe/file.tif:stream'])
def test_unsafe_paths(path):
    with pytest.raises(PipelineError):
        safe_path(Path(path))


def test_symlink_or_windows_junction_rejected(source,storage,tmp_path):
    link=tmp_path/'redirect'
    try:
        link.symlink_to(source.parent,target_is_directory=True)
    except OSError:
        if os.name != 'nt':
            raise
        # Real Windows directory reparse point when symlink privilege is absent.
        env=os.environ.copy()
        env.update(SATQUERY_TEST_LINK=str(link),SATQUERY_TEST_TARGET=str(source.parent))
        result=subprocess.run(['powershell','-NoProfile','-Command',
            'New-Item -ItemType Junction -Path $env:SATQUERY_TEST_LINK -Target $env:SATQUERY_TEST_TARGET'],env=env,capture_output=True,text=True)
        assert result.returncode == 0, result.stderr
    try:
        with pytest.raises(PipelineError,match='reparse'):
            storage.stage(link/source.name)
        with pytest.raises(PipelineError):
            Storage(link/'private-other',manifest_key=KEY)
    finally:
        if link.is_symlink():link.unlink()
        else:os.rmdir(link)  # Remove only the junction itself, never its target.


@pytest.mark.parametrize('kind',['interrupt','grow','modify'])
def test_copy_faults_cleanup(source,storage,monkeypatch,kind):
    original_open=Path.open
    triggered=False
    class FaultReader:
        def __init__(self,handle):self.handle=handle
        def __enter__(self):return self
        def __exit__(self,*args):self.handle.close()
        def fileno(self):return self.handle.fileno()
        def read(self,n):
            nonlocal triggered
            data=self.handle.read(n)
            if not triggered:
                triggered=True
                if kind=='interrupt':raise OSError('injected copy interruption')
                with original_open(source,'ab' if kind=='grow' else 'r+b') as writer:
                    if kind=='grow':writer.write(b'x'*2048)
                    else:writer.seek(8);writer.write(b'xxxx')
            return data
    storage.budgets.max_input_bytes=source.stat().st_size+10
    def patched(path,mode='r',*a,**kw):
        handle=original_open(path,mode,*a,**kw)
        return FaultReader(handle) if path==source and mode=='rb' else handle
    monkeypatch.setattr(Path,'open',patched)
    with pytest.raises((PipelineError,OSError)):
        storage.stage(source)
    assert triggered
    assert list((storage.root/'inputs').iterdir()) == []
    assert list((storage.root/'temporary').iterdir()) == []


def test_staged_hash_tampering_prevents_job(source,storage):
    m=storage.stage(source)
    _,path=storage.load(m.image_id)
    path.chmod(stat.S_IWRITE|stat.S_IREAD)
    with path.open('ab') as stream:stream.write(b'corruption')
    with pytest.raises(PipelineError,match='hash'):
        storage.load(m.image_id)
    result=JobExecutor(storage).execute(Job(operation='inspect',image_ids=[m.image_id]))
    assert not result.success and result.error.code=='INPUT_INTEGRITY'
    assert result.status=='BLOCKED' and not (storage.root/'jobs'/result.job_id/'work').exists()


def test_manifest_signature_tampering(source,storage):
    m=storage.stage(source)
    path=storage.input_directory(m.image_id)/'manifest.json'
    value=json.loads(path.read_text());value['payload']['file_bytes']+=1
    path.write_text(json.dumps(value))
    with pytest.raises(PipelineError,match='authentication'):
        storage.load(m.image_id)


def test_reprojection_outputs_manifest_retry(source,storage):
    m=storage.stage(source)
    executor=JobExecutor(storage)
    job=reproject_job(m)
    result=executor.execute(job)
    assert result.success, result.error
    assert result.status=='VERIFIED' and result.completed_at>=result.started_at
    assert result.input_hashes==[m.sha256] and result.input_crs==[m.file_metadata.crs]
    assert result.parameters==job and result.software['gdal'] and result.outputs[0].metadata.epsg==32643
    assert result.validation['grid_alignment_passed'] and not result.validation['content_registration_evaluated']
    output=storage.root/result.outputs[0].relative_path
    assert digest(output,10**6)[0]==result.outputs[0].sha256
    with rasterio.open(output) as raster:
        np.testing.assert_array_equal(raster.read(1),np.arange(16).reshape(4,4))
    assert executor.verify(result.job_id)==result
    retry=executor.execute(job)
    assert retry.success and retry.job_id!=result.job_id
    assert retry.outputs[0].relative_path!=result.outputs[0].relative_path
    assert retry.outputs[0].sha256==result.outputs[0].sha256
    output.chmod(stat.S_IWRITE|stat.S_IREAD)
    with output.open('ab') as stream:stream.write(b'changed')
    with pytest.raises(PipelineError,match='hash'):
        executor.verify(result.job_id)


def test_real_worker_failure_cleanup(source,storage):
    m=storage.stage(source)
    job=reproject_job(m)
    job.grid.crs='INVALID_CRS'
    result=JobExecutor(storage).execute(job)
    assert not result.success and result.status=='BLOCKED' and result.error.code=='INVALID_TARGET'
    assert not result.outputs and not (storage.root/'jobs'/result.job_id/'work').exists()
    assert storage.load(m.image_id)[1].exists()
    assert JobExecutor(storage).verify(result.job_id)==result


def test_real_worker_timeout_and_reap(source,storage):
    m=storage.stage(source)
    storage.runner.budgets.timeout_seconds=0.001
    started=time.monotonic()
    result=JobExecutor(storage).execute(Job(operation='inspect',image_ids=[m.image_id]))
    assert time.monotonic()-started < 10
    assert not result.success and result.error.code=='TIMEOUT'
    assert storage.runner.active==0 and not (storage.root/'jobs'/result.job_id/'work').exists()


def test_real_memory_budget_termination(source,storage):
    m=storage.stage(source)
    storage.runner.budgets.memory_bytes=1024**2
    result=JobExecutor(storage).execute(Job(operation='inspect',image_ids=[m.image_id]))
    assert not result.success and result.error.code=='MEMORY_LIMIT'
    assert storage.runner.active==0


def test_real_workspace_disk_limit(source,storage):
    m=storage.stage(source)
    storage.runner.budgets.max_output_bytes=10
    result=JobExecutor(storage).execute(Job(operation='inspect',image_ids=[m.image_id]))
    assert not result.success and result.error.code=='OUTPUT_LIMIT'


def test_concurrency_bounds_and_output_isolation(source,storage):
    m=storage.stage(source)
    executor=JobExecutor(storage)
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(lambda _:executor.execute(reproject_job(m)),range(3)))
    assert all(r.success for r in results), [r.error for r in results]
    assert storage.runner.peak_active==1 and storage.runner.active==0
    assert len({r.outputs[0].relative_path for r in results})==3
    for r in results:assert executor.verify(r.job_id).success


@pytest.mark.parametrize('changes',[
    {'operation':'shell'}, {'image_ids':['../escape']}, {'image_ids':[]},
    {'grid':{'crs':'EPSG:4326','transform':[1,0,0,0,-1,0],'width':2,'height':2}},
    {'workflow':'bitemporal'}, {'categorical':True,'resampling':'bilinear'}, {'command':'whoami'},
])
def test_invalid_job_parameters(changes):
    with pytest.raises(ValidationError):
        Job.model_validate({'operation':'inspect','image_ids':['a'*32]}|changes)


def test_key_required(tmp_path):
    with pytest.raises(ValueError):Storage(tmp_path/'private',manifest_key=b'short')


def test_alignment_job_consumes_both_inputs(source,storage,tmp_path):
    sar=tmp_path/'synthetic_sar.tif'
    with rasterio.open(sar,'w',driver='GTiff',width=4,height=4,count=1,dtype='float32',
                       crs='EPSG:32643',transform=from_origin(500020,2000000,10,10)) as dst:
        dst.write(np.full((1,4,4),7,dtype='float32'))
        dst.set_band_description(1,'VV');dst.update_tags(MODALITY='sar')
    a,b=storage.stage(source),storage.stage(sar)
    result=JobExecutor(storage).execute(Job(operation='align',image_ids=[a.image_id,b.image_id],workflow='optical_sar'))
    assert result.success, result.error
    assert result.input_hashes==[a.sha256,b.sha256] and len(result.outputs)==2
    assert all(o.metadata.width==2 and o.metadata.height==4 for o in result.outputs)
    assert result.outputs[0].metadata.transform==result.outputs[1].metadata.transform
    with rasterio.open(storage.root/result.outputs[0].relative_path) as aout, rasterio.open(storage.root/result.outputs[1].relative_path) as bout:
        np.testing.assert_array_equal(aout.read(1),np.arange(16).reshape(4,4)[:,2:])
        np.testing.assert_array_equal(bout.read(1),np.full((4,2),7))
    assert not result.validation['coregistration_verified']


def test_failure_after_first_pair_output_removes_all_artifacts(source,storage,tmp_path):
    sar=tmp_path/'synthetic_complex.tif'
    with rasterio.open(sar,'w',driver='GTiff',width=4,height=4,count=1,dtype='complex64',
                       crs='EPSG:32643',transform=from_origin(500000,2000000,10,10)) as dst:
        dst.write(np.ones((1,4,4),dtype='complex64'))
        dst.set_band_description(1,'VV');dst.update_tags(MODALITY='sar')
    a,b=storage.stage(source),storage.stage(sar)
    result=JobExecutor(storage).execute(Job(operation='align',image_ids=[a.image_id,b.image_id],workflow='optical_sar'))
    assert not result.success and result.error is not None
    assert list((storage.root/'jobs'/result.job_id).iterdir())==[storage.root/'jobs'/result.job_id/'manifest.json']


def test_benchmark_registry_required_for_png(tmp_path):
    path=tmp_path/'synthetic.png'
    with rasterio.open(path,'w',driver='PNG',width=2,height=2,count=1,dtype='uint8') as dst:
        dst.write(np.ones((1,2,2),dtype='uint8'))
    untrusted=Storage(tmp_path/'untrusted',manifest_key=KEY)
    with pytest.raises(PipelineError):untrusted.stage(path,unverified_information={'benchmark':'approved'})
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    approved=Storage(tmp_path/'approved',manifest_key=KEY,benchmarks={sha:'synthetic-policy-fixture'})
    m=approved.stage(path)
    assert m.file_metadata.driver=='PNG' and m.file_metadata.benchmark_id=='synthetic-policy-fixture'
    assert m.file_metadata.crs is None
    assert JobExecutor(approved).execute(Job(operation='inspect',image_ids=[m.image_id])).success


def test_aggregate_input_limit(source,storage):
    m=storage.stage(source)
    storage.budgets.max_input_bytes=m.file_bytes+1
    result=JobExecutor(storage).execute(Job(operation='align',image_ids=[m.image_id,m.image_id],workflow='bitemporal'))
    assert not result.success and result.error.code=='SIZE_LIMIT'


def test_missing_input_job_has_failure_manifest(storage):
    executor=JobExecutor(storage)
    result=executor.execute(Job(operation='inspect',image_ids=['0'*32]))
    assert not result.success and result.error.code=='FileNotFoundError'
    assert executor.verify(result.job_id)==result


def test_output_manifest_authentication(source,storage):
    m=storage.stage(source);executor=JobExecutor(storage)
    result=executor.execute(Job(operation='inspect',image_ids=[m.image_id]))
    assert result.success
    path=storage.root/'jobs'/result.job_id/'manifest.json'
    value=json.loads(path.read_text());value['payload']['parameters']['resampling']='cubic'
    path.write_text(json.dumps(value))
    with pytest.raises(PipelineError,match='authentication'):executor.verify(result.job_id)


def test_manifest_budget_failure_cleans_staging(source,tmp_path):
    storage=Storage(tmp_path/'private',manifest_key=KEY,budgets=Budgets(max_manifest_bytes=100))
    with pytest.raises(PipelineError):storage.stage(source)
    assert not list((storage.root/'temporary').iterdir())
    assert not list((storage.root/'inputs').iterdir())


def test_unapproved_type_rejected(tmp_path,storage):
    path=tmp_path/'fake.exe';path.write_bytes(b'not an executable')
    with pytest.raises(PipelineError,match='suffix'):storage.stage(path)


def test_queue_wait_respects_deadline(source,storage):
    m=storage.stage(source)
    storage.runner.budgets.timeout_seconds=0.02
    assert storage.runner._slots.acquire(timeout=1)
    try:
        result=JobExecutor(storage).execute(Job(operation='inspect',image_ids=[m.image_id]))
        assert not result.success and result.error.code=='TIMEOUT' and 'queue' in result.error.message.lower()
    finally:
        storage.runner._slots.release()
    assert storage.runner.active==0


def test_integrity_hash_deadline(source):
    with pytest.raises(PipelineError,match='deadline'):digest(source,10**6,deadline=time.monotonic()-1)


def test_missing_key_fails_before_storage_creation(tmp_path):
    root=tmp_path/'private'
    with pytest.raises(ValueError,match='secret'):Storage(root)
    with pytest.raises(ValueError,match='secret'):Storage(root,manifest_key=None)
    assert not root.exists()


def test_key_file_loading_and_missing_configuration(tmp_path):
    path=tmp_path/'ephemeral.key'
    with pytest.raises(PipelineError,match='unavailable'):load_signing_key(path)
    path.write_bytes(secrets.token_bytes(32))
    assert load_signing_key(path)==path.read_bytes()
    path.write_bytes(b'bad length')
    with pytest.raises(PipelineError,match='32 raw'):load_signing_key(path)
    path.write_bytes(secrets.token_bytes(33))
    with pytest.raises(PipelineError,match='32 raw'):load_signing_key(path)


def test_wrong_key_rejects_old_manifests_and_restart_works(source,storage):
    m=storage.stage(source)
    wrong=Storage(storage.root,manifest_key=secrets.token_bytes(32))
    with pytest.raises(PipelineError,match='authentication'):wrong.load(m.image_id)
    restarted=Storage(storage.root,manifest_key=KEY)
    assert restarted.load(m.image_id)[0]==m
    raw=(storage.input_directory(m.image_id)/'manifest.json').read_bytes()
    assert KEY not in raw and KEY.hex().encode() not in raw


@pytest.mark.parametrize('signature',[None, {}, '0'*64, 'x'*64])
def test_invalid_signature_fail_closed(source,storage,signature):
    m=storage.stage(source)
    path=storage.input_directory(m.image_id)/'manifest.json'
    value=json.loads(path.read_text());value['hmac_sha256']=signature
    path.write_text(json.dumps(value))
    with pytest.raises(PipelineError,match='authentication'):storage.load(m.image_id)


def test_real_worker_crash_reaped_and_failure_recorded(source,storage,monkeypatch):
    from backend.app.pipeline import runner
    m=storage.stage(source)
    original=runner.subprocess.Popen
    children=[]
    def killed_process(*a,**kw):
        child=original(*a,**kw)
        children.append(child)
        child.kill()  # Simulate abrupt native-worker death using a real process.
        child.wait(timeout=5)
        return child
    monkeypatch.setattr(runner.subprocess,'Popen',killed_process)
    result=JobExecutor(storage).execute(reproject_job(m))
    assert not result.success and result.error.code=='WORKER_EXIT'
    assert len(children)==1 and children[0].poll() is not None
    assert storage.runner.active==0 and not (storage.root/'jobs'/result.job_id/'work').exists()
    assert JobExecutor(storage).verify(result.job_id)==result


def test_failed_success_manifest_commit_removes_outputs(source,storage,monkeypatch):
    from backend.app.pipeline import jobs
    m=storage.stage(source)
    original=jobs.write_json
    def fail_success(path,record,*args,**kwargs):
        if record.success:raise OSError('injected manifest disk failure')
        return original(path,record,*args,**kwargs)
    monkeypatch.setattr(jobs,'write_json',fail_success)
    executor=JobExecutor(storage)
    result=executor.execute(reproject_job(m))
    assert not result.success and not result.outputs and result.error.code=='OSError'
    assert not (storage.root/'jobs'/result.job_id/'work').exists()
    assert executor.verify(result.job_id)==result


def test_initial_manifest_failure_cleans_empty_job(source,storage):
    m=storage.stage(source)
    storage.budgets.max_manifest_bytes=100
    with pytest.raises(PipelineError):JobExecutor(storage).execute(Job(operation='inspect',image_ids=[m.image_id]))
    assert not list((storage.root/'jobs').iterdir())
