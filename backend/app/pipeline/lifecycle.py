"""Durable logical jobs, bounded attempts, recovery and explicit retention."""
from contextlib import ExitStack
import time
import uuid
from pathlib import Path

from backend.app.schemas.pipeline import Job
from backend.app.schemas.operations import DurableJob
from .files import PipelineError, digest, inside, remove_owned
from .locks import FileLock
from .state import usage


class Lifecycle:
    def __init__(self, executor):
        self.executor = executor
        self.storage = executor.storage
        self.state = self.storage.state

    def get(self, job_id):
        with self.state.transaction(read_only=True) as db:
            return self.state.job(db,job_id)

    def submit(self, job):
        job = Job.model_validate(job.model_dump() if isinstance(job,Job) else job)
        if job.operation=='infer':
            from backend.app.ai.registry import ModelRegistry
            job=job.model_copy(update={'inference':ModelRegistry(self.storage).pin(job.inference)})
        record = DurableJob(job_id=uuid.uuid4().hex,parameters=job,lifecycle='queued',
                            created_at=time.time(),updated_at=time.time())
        with self.state.transaction() as db:
            for identity in job.image_ids:
                name='image-deletion:'+identity
                if db.execute('SELECT 1 FROM records WHERE name=?',(name,)).fetchone():
                    self.state.get(db,name)
                    raise PipelineError('IMAGE_DELETED','Deleted inputs cannot be submitted to a worker.')
            records = self.state.records(db,'job:')
            if sum(r['lifecycle']!='retired' for _,r in records)>=self.state.policy.max_retained_jobs:
                raise PipelineError('JOB_CAPACITY','Retained job capacity is exhausted; run explicit retention.')
            if self.state.accounting(db)['admitted_bytes'] > self.state.policy.aggregate_bytes:
                raise PipelineError('AGGREGATE_QUOTA','Existing usage exceeds aggregate quota policy.')
            self.state.put(db,'job:'+record.job_id,record)
            self.state.event(db,'submit',record.job_id)
        return record.job_id

    def _result(self, record):
        outcome = record.outcome
        if not outcome or outcome['attempt_id'] not in record.attempts:
            raise PipelineError('STATE_INTEGRITY','Finalized job lacks a consistent result reference.')
        result = self.executor._verify(outcome['attempt_id'])
        path = self.storage.root/'jobs'/outcome['attempt_id']/'manifest.json'
        if digest(path,self.storage.budgets.max_manifest_bytes)[0]!=outcome['manifest_sha256']:
            raise PipelineError('STATE_INTEGRITY','Published manifest differs from durable commit.')
        if result.parameters != record.parameters or result.success != (record.lifecycle=='completed'):
            raise PipelineError('STATE_INTEGRITY','Result does not match durable parameters/status.')
        return result

    def run(self, job_id):
        s, state = self.storage,self.state
        # This lock covers an entire bounded attempt, not a short state update.
        # Duplicate execution callers must be able to await that attempt and read
        # its authenticated result. Keep waiting finite; never steal ownership or
        # extend the worker deadline. Other control locks retain the short timeout.
        wait_seconds=s.budgets.timeout_seconds+state.policy.lock_timeout_seconds
        with FileLock(s.root,'owner-'+job_id).held(wait_seconds):
            with state.transaction() as db:
                record=state.job(db,job_id)
                if record.lifecycle in ('completed','failed','cancelled') and record.outcome:
                    return self._result(record)
                if record.lifecycle!='queued':
                    raise PipelineError('JOB_NOT_QUEUED','Only queued jobs can begin an attempt.')
                if len(record.attempts)>=state.policy.max_attempts:
                    raise PipelineError('RETRY_LIMIT','Attempt limit reached.')
                attempt=uuid.uuid4().hex
                amount=s.budgets.max_output_bytes+2*s.budgets.max_manifest_bytes
                state.reserve(db,attempt,amount,['jobs/'+attempt],job_id,'job')
                record=state.transition(db,record,'active',attempts=record.attempts+[attempt],outcome=None,failure=None)
                state.put(db,'attempt:'+attempt,{'job_id':job_id,'attempt_id':attempt})
            try:
                result=self.executor._execute(record.parameters,attempt_id=attempt)
                with state.transaction() as db:
                    current=state.job(db,job_id)
                    if current.lifecycle!='active' or current.attempts[-1]!=attempt:
                        raise PipelineError('STATE_CONFLICT','Attempt lost ownership; publication refused.')
                    result=self.executor._verify(attempt)
                    path=s.root/'jobs'/attempt/'manifest.json'
                    outcome={'attempt_id':attempt,'manifest_sha256':digest(path,s.budgets.max_manifest_bytes)[0]}
                    state.transition(db,current,'completed' if result.success else ('cancelled' if result.error and result.error.code=='CANCELLED' else 'failed'),outcome=outcome,
                                     failure=result.error.model_dump() if result.error else None)
                    state.release(db,attempt)
                return result
            except BaseException as exc:
                # Do not destroy a potentially fully published manifest: recovery
                # authenticates it before choosing completion versus interruption.
                with state.transaction() as db:
                    current=state.job(db,job_id)
                    if current.lifecycle=='active':
                        state.event(db,'attempt_exception',job_id,code=getattr(exc,'code',type(exc).__name__))
                raise

    def retry(self, job_id):
        with FileLock(self.storage.root,'owner-'+job_id).held(self.state.policy.lock_timeout_seconds):
            with self.state.transaction() as db:
                record=self.state.job(db,job_id)
                if record.lifecycle not in ('failed','interrupted'):
                    raise PipelineError('INVALID_TRANSITION','Only failed/interrupted jobs may be retried explicitly.')
                if len(record.attempts)>=self.state.policy.max_attempts:
                    raise PipelineError('RETRY_LIMIT','Attempt limit reached.')
                self.state.transition(db,record,'queued',outcome=None,failure=None)
        return job_id

    def cancel(self, job_id):
        with FileLock(self.storage.root,'owner-'+job_id).held(self.state.policy.lock_timeout_seconds):
            with self.state.transaction() as db:
                record=self.state.job(db,job_id)
                if record.lifecycle=='cancelled':return record
                if record.lifecycle not in ('queued','interrupted'):
                    raise PipelineError('INVALID_TRANSITION','Cancellation requires queued or recovered interrupted work.')
                return self.state.transition(db,record,'cancelled',failure={'code':'CANCELLED','message':'Operator cancelled.'})

    def request_cancel(self,job_id):
        # Do not wait for the running owner's lock: persist a request for its monitor.
        with self.state.transaction() as db:
            record=self.state.job(db,job_id)
            if record.lifecycle=='active':
                attempt=record.attempts[-1]
                self.state.put(db,'cancel:'+attempt,{'attempt_id':attempt,'job_id':job_id,'requested_at':time.time()})
                self.state.event(db,'cancel_requested',job_id,attempt=attempt)
                return {'job_id':job_id,'state':'cancellation_requested'}
            if record.lifecycle in ('completed','failed','cancelled'):return {'job_id':job_id,'state':record.lifecycle}
            if record.lifecycle in ('queued','interrupted'):
                record=self.state.transition(db,record,'cancelled',failure={'code':'CANCELLED','message':'Operator cancelled before execution.'})
                return {'job_id':job_id,'state':record.lifecycle}
            raise PipelineError('INVALID_TRANSITION','This lifecycle cannot accept cancellation.')

    def recover(self):
        decisions=[]
        with self.state.transaction() as db:
            self.state.validate_catalog(db)
            ids=[r['job_id'] for _,r in self.state.records(db,'job:') if r['lifecycle']=='active']
        for job_id in ids:
            owner=FileLock(self.storage.root,'owner-'+job_id)
            if not owner.acquire():
                decisions.append({'job_id':job_id,'decision':'active_owner'});continue
            try:
                record=self.get(job_id)
                if record.lifecycle!='active':continue
                attempt=record.attempts[-1]
                with FileLock(self.storage.root,'worker-'+attempt).held():
                    folder=inside(self.storage.root,self.storage.root/'jobs'/attempt)
                    path=folder/'manifest.json'
                    with self.state.transaction() as db:
                        record=self.state.job(db,job_id)
                        if path.exists():
                            result=self.executor._verify(attempt)
                            if result.parameters!=record.parameters:
                                raise PipelineError('STATE_INTEGRITY','Recovery parameters do not match committed job.')
                            if result.completed_at is not None:
                                outcome={'attempt_id':attempt,'manifest_sha256':digest(path,self.storage.budgets.max_manifest_bytes)[0]}
                                state_name='completed' if result.success else ('cancelled' if result.error and result.error.code=='CANCELLED' else 'failed')
                                self.state.transition(db,record,state_name,outcome=outcome,
                                    failure=result.error.model_dump() if result.error else None)
                                self.state.release(db,attempt)
                                self.state.event(db,'recovered_publication',job_id,attempt=attempt)
                                decisions.append({'job_id':job_id,'decision':state_name});continue
                        # Missing/initial signed record is not a successful result.
                        remove_owned(self.storage.root,folder)
                        self.state.transition(db,record,'interrupted',failure={
                            'code':'INTERRUPTED','message':'Owner exited without an authenticated terminal result.'})
                        self.state.release(db,attempt)
                        self.state.event(db,'recovered_interruption',job_id,attempt=attempt)
                        decisions.append({'job_id':job_id,'decision':'interrupted'})
            except PipelineError as exc:
                with self.state.transaction() as db:
                    self.state.event(db,'recovery_refused',job_id,code=exc.code)
                decisions.append({'job_id':job_id,'decision':'refused','code':exc.code})
            finally:
                owner.release()
        decisions.extend(self.recover_staging())
        return decisions

    def recover_staging(self):
        decisions=[]
        with self.state.transaction() as db:
            stages=[(name.split(':',1)[1],r) for name,r in self.state.records(db,'reservation:') if r['kind']=='stage']
        for identity,reservation in stages:
            try:
                with FileLock(self.storage.root,'stage-'+identity).held(), FileLock(self.storage.root,'worker-'+identity).held():
                    final=self.storage.input_directory(identity)
                    if final.exists():self.storage.load(identity)
                    temporary=inside(self.storage.root,self.storage.root/'temporary'/identity)
                    remove_owned(self.storage.root,temporary)
                    with self.state.transaction() as db:
                        self.state.release(db,identity)
                        self.state.event(db,'recover_staging',identity,kept_authenticated_input=final.exists())
                    decisions.append({'image_id':identity,'decision':'staging_reconciled'})
            except PipelineError as exc:
                decisions.append({'image_id':identity,'decision':'refused','code':exc.code})
        return decisions

    def retention(self, *, dry_run=True, at=None):
        at=time.time() if at is None else at
        actions=[]
        with self.state.transaction() as db:
            ids=[r['job_id'] for _,r in self.state.records(db,'job:')]
        for job_id in ids:
            owner=FileLock(self.storage.root,'owner-'+job_id)
            if not owner.acquire():continue
            try:
                record=self.get(job_id)
                if record.lifecycle not in ('completed','failed','cancelled','interrupted','retiring'):continue
                if record.lifecycle!='retiring' and at-record.updated_at<self.state.policy.retention_seconds:continue
                with ExitStack() as stack:
                    for attempt in record.attempts:
                        stack.enter_context(FileLock(self.storage.root,'worker-'+attempt).held())
                    if record.lifecycle=='retiring':
                        inventory=record.outcome['retention_inventory']
                    else:
                        inventory={}
                        for attempt in record.attempts:
                            folder=inside(self.storage.root,self.storage.root/'jobs'/attempt)
                            if folder.exists():
                                manifest=self.executor._verify(attempt)
                                observed=usage(folder)
                                allowed={'manifest.json'} | {str((self.storage.root/o.relative_path).relative_to(folder)).replace('\\','/') for o in manifest.outputs}
                                if set(observed)!=allowed:
                                    raise PipelineError('RETENTION_INTEGRITY','Directory contains files outside the authenticated artifact manifest.')
                                for relative,size in observed.items():
                                    path=inside(self.storage.root,folder/relative)
                                    inventory[path.relative_to(self.storage.root).as_posix()]={'sha256':digest(path,max(size,1))[0],'size':size}
                        if record.lifecycle=='completed':self._result(record)
                    # Re-validate inventories before deletion, including resumed cleanup.
                    actual={}
                    for attempt in record.attempts:
                        folder=inside(self.storage.root,self.storage.root/'jobs'/attempt)
                        if folder.exists():
                            actual.update({(folder/k).relative_to(self.storage.root).as_posix():v for k,v in usage(folder).items()})
                    if any(p not in inventory for p in actual):
                        raise PipelineError('RETENTION_INTEGRITY','Unexpected files in a retiring artifact directory.')
                    for path,size in actual.items():
                        if digest(self.storage.root/path,max(size,1))!=(inventory[path]['sha256'],inventory[path]['size']):
                            raise PipelineError('RETENTION_INTEGRITY','Retiring artifact changed after authentication.')
                    if dry_run:
                        actions.append({'job_id':job_id,'action':'eligible','files':len(actual)});continue
                    if record.lifecycle!='retiring':
                        with self.state.transaction() as db:
                            record=self.state.transition(db,self.state.job(db,job_id),'retiring',
                                outcome={**(record.outcome or {}),'retention_inventory':inventory})
                    for attempt in record.attempts:
                        remove_owned(self.storage.root,self.storage.root/'jobs'/attempt)
                    with self.state.transaction() as db:
                        self.state.transition(db,self.state.job(db,job_id),'retired')
                        self.state.event(db,'retention_removed',job_id,reason='configured_retention',files=list(inventory))
                    actions.append({'job_id':job_id,'action':'removed','files':len(actual)})
            except (PipelineError,OSError) as exc:
                actions.append({'job_id':job_id,'action':'refused','code':getattr(exc,'code',type(exc).__name__)})
            finally:
                owner.release()
        return actions
