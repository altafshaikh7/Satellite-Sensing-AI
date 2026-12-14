"""Authenticated SQLite state, atomic admissions and conservative accounting."""
from contextlib import contextmanager, nullcontext
import hashlib
import hmac
import json
import os
import re
from pathlib import Path
import sqlite3
import stat
import time
import uuid

from backend.app.schemas.operations import DurableJob
from .files import PipelineError, canonical, inside, safe_path, read_json, write_json
from .locks import FileLock


TRANSITIONS = {
    'queued': {'active','cancelled'},
    'active': {'completed','failed','interrupted','cancelled'},
    'interrupted': {'queued','cancelled','retiring'},
    'failed': {'queued','retiring'},
    'completed': {'retiring'},
    'cancelled': {'retiring'},
    'retiring': {'retired'},
    'retired': set(),
}


def usage(root):
    """Count every file, including unknown data. Refuse filesystem redirection."""
    totals = {}
    # This runs inside the serialized reservation transaction. Validate the
    # ancestor chain once per directory and inspect every child without following
    # links. Do not reuse a cached quota or silently ignore unreadable directories.
    pending = [safe_path(root)]
    while pending:
        base = pending.pop()
        try:
            entries = os.scandir(safe_path(base))
        except FileNotFoundError:
            if base == root:
                raise
            continue  # Concurrent temporary directory finalization.
        with entries:
            for entry in entries:
                try:
                    info = entry.stat(follow_symlinks=False)
                except FileNotFoundError:
                    continue
                if (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400
                        or ':' in entry.name):
                    raise PipelineError('UNSAFE_PATH', 'Invalid entry in managed storage.')
                path = base / entry.name
                if stat.S_ISDIR(info.st_mode):
                    pending.append(path)
                else:
                    totals[path.relative_to(root).as_posix()] = info.st_size
    return totals


class State:
    def __init__(self, storage):
        self.storage = storage
        self.root = storage.root
        self.policy = storage.operations
        self.control = inside(self.root, self.root/'.control')
        self.control.mkdir(exist_ok=True)
        self.db = inside(self.root, self.control/'state.sqlite3')
        self.marker = inside(self.root,self.control/'state-format.json')
        self.domain = str(self.root.resolve()).encode('utf-8') + b':state-v1:'
        self.initialized = False
        with FileLock(self.root, 'initialize').held(self.policy.lock_timeout_seconds):
            existing_marker=self.marker.exists()
            if existing_marker:
                marker=read_json(self.marker,8192,self.storage.key)
                if marker.get('schema_version')!=1 or marker.get('root')!=str(self.root.resolve()) or not re.fullmatch('[0-9a-f]{32}',marker.get('store_id','')):
                    raise PipelineError('STATE_INTEGRITY','Invalid durable-store identity marker.')
                self.store_id=marker['store_id']
            else:
                if self.db.exists() and self.db.stat().st_size:
                    raise PipelineError('STATE_INTEGRITY','Durable-store marker missing; refusing to recreate existing state.')
                self.store_id=uuid.uuid4().hex
            with self.transaction() as db:
                version = db.execute('PRAGMA user_version').fetchone()[0]
                if version == 0:
                    if existing_marker:
                        raise PipelineError('STATE_MISSING','Durable database is missing/empty but its store marker exists.')
                    tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
                    if tables:
                        raise PipelineError('STATE_VERSION', 'Unversioned existing state cannot be silently replaced.')
                    db.execute('CREATE TABLE records (name TEXT PRIMARY KEY, payload BLOB NOT NULL, mac TEXT NOT NULL)')
                    db.execute('PRAGMA user_version=1')
                    self.put(db, 'configuration', self.configuration())
                    write_json(self.marker,{'schema_version':1,'root':str(self.root.resolve()),'store_id':self.store_id},8192,self.storage.key)
                elif version != 1:
                    raise PipelineError('STATE_VERSION', 'Unsupported state schema; explicit migration required.')
                if self.get(db,'configuration') != self.configuration():
                    raise PipelineError('CONFIGURATION_CONFLICT', 'Processes sharing a root must use the same operational policy and worker limit.')
        self.initialized = True

    def configuration(self):
        return {'schema_version':1,'store_id':self.store_id, 'policy':self.policy.model_dump(mode='json'),
                'workers':self.storage.budgets.concurrency}

    @contextmanager
    def transaction(self, *, read_only=False):
        # Queue competing writers before SQLite reserves a transaction. A busy
        # caller must retry at admission, never replay an already executed body.
        admission = nullcontext() if read_only else FileLock(
            self.root, 'sqlite-writer').held(self.policy.lock_timeout_seconds)
        with admission, self._connection(read_only) as db:
            yield db

    @contextmanager
    def _connection(self, read_only):
        safe_path(self.db)
        # Sidecar redirection is rejected before SQLite may create/open it.
        for suffix in ('-journal','-wal','-shm'):
            safe_path(Path(str(self.db)+suffix))
        connection = sqlite3.connect(self.db, timeout=self.policy.lock_timeout_seconds)
        try:
            connection.execute('PRAGMA synchronous=FULL')
            # Status polls need a committed snapshot, not a writer reservation.
            # Keep all path checks and signed configuration checks on both paths.
            if read_only:
                connection.execute('PRAGMA query_only=ON')
                connection.execute('BEGIN')
            else:
                connection.execute('BEGIN IMMEDIATE')
            if self.initialized:
                if connection.execute('PRAGMA user_version').fetchone()[0]!=1:
                    raise PipelineError('STATE_VERSION','State version changed; explicit migration required.')
                if self.get(connection,'configuration')!=self.configuration():
                    raise PipelineError('CONFIGURATION_CONFLICT','Operational configuration changed.')
            yield connection
            connection.commit()
        except sqlite3.Error as exc:
            connection.rollback()
            if getattr(exc, 'sqlite_errorcode', 0) & 255 in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise PipelineError('BUSY', 'Database lease timed out.') from exc
            raise PipelineError('STATE_DATABASE', 'Durable state transaction failed; no success is inferred.') from exc
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def put(self, db, name, value):
        payload = canonical(value)
        if len(payload) > self.storage.budgets.max_manifest_bytes:
            raise PipelineError('STATE_LIMIT', 'Durable record exceeds configured JSON budget.')
        mac = hmac.new(self.storage.key,self.domain+name.encode()+b'\0'+payload,'sha256').hexdigest()
        db.execute('INSERT OR REPLACE INTO records VALUES (?,?,?)',(name,payload,mac))

    def get(self, db, name):
        row = db.execute('SELECT payload,mac FROM records WHERE name=?',(name,)).fetchone()
        if row is None:
            raise PipelineError('STATE_MISSING', 'Required durable record is missing.')
        payload, mac = row
        if not isinstance(payload,bytes) or len(payload)>self.storage.budgets.max_manifest_bytes or not isinstance(mac,str) or not re.fullmatch('[0-9a-f]{64}',mac):
            raise PipelineError('STATE_INTEGRITY', 'Invalid durable record encoding.')
        expected = hmac.new(self.storage.key,self.domain+name.encode()+b'\0'+payload,'sha256').hexdigest()
        if not hmac.compare_digest(mac,expected):
            raise PipelineError('STATE_INTEGRITY', 'Durable record authentication failed.')
        try:
            return json.loads(payload)
        except ValueError as exc:
            raise PipelineError('STATE_INTEGRITY', 'Durable JSON is corrupt.') from exc

    def records(self, db, prefix):
        names = [r[0] for r in db.execute('SELECT name FROM records WHERE name LIKE ? ORDER BY name',(prefix+'%',))]
        return [(name,self.get(db,name)) for name in names]

    def job(self, db, job_id):
        import re
        if not re.fullmatch('[0-9a-f]{32}',job_id):
            raise PipelineError('UNSAFE_ID','Invalid durable job ID.')
        try:
            record = DurableJob.model_validate(self.get(db,'job:'+job_id))
        except PipelineError:
            raise
        except ValueError as exc:
            raise PipelineError('STATE_INTEGRITY','Durable job violates its schema.') from exc
        if record.job_id != job_id:
            raise PipelineError('STATE_INTEGRITY','Durable identity mismatch.')
        if len(record.attempts)>self.policy.max_attempts or len(set(record.attempts))!=len(record.attempts):
            raise PipelineError('STATE_INTEGRITY','Inconsistent attempt history.')
        if any(not re.fullmatch('[0-9a-f]{32}',a) for a in record.attempts):
            raise PipelineError('STATE_INTEGRITY','Malformed persisted attempt ID.')
        if record.lifecycle=='active' and not record.attempts:
            raise PipelineError('STATE_INTEGRITY','Active job lacks an attempt.')
        if record.lifecycle=='active':
            attempt=record.attempts[-1]
            reference=self.get(db,'attempt:'+attempt)
            reservation=self.get(db,'reservation:'+attempt)
            if reference.get('job_id')!=job_id or reservation.get('owner')!=job_id:
                raise PipelineError('STATE_INTEGRITY','Active attempt ownership is inconsistent.')
        return record

    def validate_catalog(self,db):
        for _,event in self.records(db,'event:'):
            if event['action']=='submit':self.job(db,event['identity'])
        for name,_ in self.records(db,'job:'):
            record=self.job(db,name.split(':',1)[1])
            for attempt in record.attempts:
                reference=self.get(db,'attempt:'+attempt)
                if reference.get('job_id')!=record.job_id or reference.get('attempt_id')!=attempt:
                    raise PipelineError('STATE_INTEGRITY','Job history disagrees with its attempt catalog.')
        for name,reference in self.records(db,'attempt:'):
            record=self.job(db,reference['job_id'])
            if name.split(':',1)[1] not in record.attempts:
                raise PipelineError('STATE_INTEGRITY','Attempt catalog disagrees with its logical job.')

    def event(self, db, action, identity, **details):
        self.put(db,'event:'+uuid.uuid4().hex,{'at':time.time(),'action':action,'identity':identity,**details})

    def transition(self, db, record, lifecycle, **changes):
        if lifecycle not in TRANSITIONS[record.lifecycle]:
            raise PipelineError('INVALID_TRANSITION',f'Cannot transition {record.lifecycle} to {lifecycle}.')
        previous = record.lifecycle
        record = record.model_copy(update={'lifecycle':lifecycle,'updated_at':time.time(),
                                            'revision':record.revision+1,**changes})
        self.put(db,'job:'+record.job_id,record)
        self.event(db,'transition',record.job_id,previous=previous,lifecycle=lifecycle,revision=record.revision)
        return record

    def accounting(self, db):
        files = usage(self.root)
        physical = sum(files.values())
        outstanding = 0
        reservations = self.records(db,'reservation:')
        for name,r in reservations:
            identity=name.split(':',1)[1]
            self.validate_reservation(identity,r)
            prefixes = r['paths']
            for path in prefixes:
                inside(self.root,self.root/path)
            used = sum(size for path,size in files.items() if any(path==prefix or path.startswith(prefix+'/') for prefix in prefixes))
            outstanding += max(0,r['bytes']-used)
        control=sum(size for path,size in files.items() if path.startswith('.control/'))
        return {'physical_bytes':physical,'control_bytes':control,'reserved_remaining_bytes':outstanding,
                'admitted_bytes':physical+outstanding+max(0,self.policy.control_reserve_bytes-control),
                'limit_bytes':self.policy.aggregate_bytes,'reservations':len(reservations)}

    def reserve(self, db, identity, amount, paths, owner, kind):
        value={'bytes':amount,'paths':paths,'owner':owner,'kind':kind,'at':time.time()}
        self.validate_reservation(identity,value)
        if db.execute('SELECT 1 FROM records WHERE name=?',('reservation:'+identity,)).fetchone():
            raise PipelineError('STATE_CONFLICT','Reservation already exists.')
        account = self.accounting(db)
        if account['admitted_bytes']+amount>self.policy.aggregate_bytes:
            raise PipelineError('AGGREGATE_QUOTA','Aggregate quota cannot admit this reservation.')
        self.put(db,'reservation:'+identity,value)
        self.event(db,'reserve',identity,bytes=amount,kind=kind)

    def validate_reservation(self, identity, value):
        try:
            expected=['jobs/'+identity] if value['kind']=='job' else ['temporary/'+identity,'inputs/'+identity]
            valid=(re.fullmatch('[0-9a-f]{32}',identity) and re.fullmatch('[0-9a-f]{32}',value['owner'])
                and value['kind'] in ('job','stage') and value['paths']==expected
                and type(value['bytes']) is int and value['bytes']>0)
        except (KeyError,TypeError):valid=False
        if not valid:raise PipelineError('STATE_INTEGRITY','Malformed capacity reservation.')

    def release(self, db, identity):
        db.execute('DELETE FROM records WHERE name=?',('reservation:'+identity,))
        self.event(db,'release',identity)

    def snapshot(self):
        with self.transaction(read_only=True) as db:
            return self.accounting(db)
