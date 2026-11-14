"""Streaming snapshots and authenticated manifests in a private local store."""
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
import stat
import shutil
import time
import uuid

from backend.app.schemas.pipeline import Budgets, InputManifest
from backend.app.schemas.raster import Declaration, RasterMetadata, ValidationResult
from backend.app.schemas.alignment import ProductMetadata
from backend.app.schemas.operations import OperationalPolicy
from backend.app.geospatial.sensor_adapters import adapt_sensor
from .files import PipelineError, safe_path, inside, digest, write_json, read_json, remove_owned
from .runner import Runner


def now():
    return datetime.now(timezone.utc)


def fingerprint(info):
    # Windows stat/fstat ctime semantics differ; compare identity, size and mtime,
    # then independently reread the content hash after copying.
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


class Storage:
    """Key and hash-indexed trust registries must come from application configuration.

    Filesystem ACL provisioning and secret custody are deployment responsibilities.
    Do not share this root with an untrusted writer.
    """
    def __init__(self, root, *, manifest_key=None, budgets=None, products=None, benchmarks=None, operations=None):
        if not isinstance(manifest_key, bytes) or len(manifest_key) < 32:
            raise ValueError('Supply an application-owned secret of at least 32 bytes.')
        self.root = safe_path(Path(root))
        self.root.mkdir(parents=True, exist_ok=True)
        self.key = manifest_key
        self.budgets = (budgets or Budgets()).model_copy(deep=True)
        self.operations = (operations or OperationalPolicy()).model_copy(deep=True)
        self._state = None
        self.products = {k: ProductMetadata.model_validate(v).model_copy(deep=True) for k,v in (products or {}).items()}
        self.benchmarks = dict(benchmarks or {})
        if any(not re.fullmatch('[0-9a-f]{64}', k) for k in [*self.products, *self.benchmarks]):
            raise ValueError('Trust registries must use SHA-256 keys.')
        for name in ('inputs', 'jobs', 'temporary'):
            inside(self.root, self.root/name).mkdir(exist_ok=True)
        self.runner = Runner(self.budgets)
        self.runner.coordination_root = self.root
        self.runner.quota_check = self.check_quota
        self.runner.cancel_check = self.cancel_requested

    def cancel_requested(self,attempt_id):
        with self.state.transaction() as db:
            name='cancel:'+attempt_id
            if not db.execute('SELECT 1 FROM records WHERE name=?',(name,)).fetchone():return False
            return self.state.get(db,name).get('attempt_id')==attempt_id

    @property
    def state(self):
        if self._state is None:
            from .state import State
            self._state = State(self)
        return self._state

    def check_quota(self):
        account = self.state.snapshot()
        if account['admitted_bytes'] > account['limit_bytes']:
            raise PipelineError('AGGREGATE_QUOTA','Managed root usage exceeded aggregate policy.')
        return account

    def input_directory(self, image_id):
        if not re.fullmatch('[0-9a-f]{32}', image_id):
            raise PipelineError('UNSAFE_ID', 'Malformed internal image ID.')
        return inside(self.root, self.root/'inputs'/image_id)

    def load(self, image_id, *, verify=True, deadline=None):
        folder = self.input_directory(image_id)
        value = read_json(inside(self.root, folder/'manifest.json'), self.budgets.max_manifest_bytes, self.key)
        manifest = InputManifest.model_validate(value)
        if manifest.image_id != image_id:
            raise PipelineError('MANIFEST_INTEGRITY', 'Manifest identity mismatch.')
        path = inside(self.root, self.root/manifest.relative_path)
        if path.parent != folder or path.name not in ('content.tif','content.tiff','content.png','content.jpg','content.jpeg'):
            raise PipelineError('MANIFEST_INTEGRITY', 'Unexpected content location.')
        if verify and digest(path, self.budgets.max_input_bytes, deadline) != (manifest.sha256, manifest.file_bytes):
            raise PipelineError('INPUT_INTEGRITY', 'Staged content hash or size changed.')
        return manifest, path

    def stage(self, source, *, declaration=None, unverified_information=None):
        from .locks import FileLock
        identity=uuid.uuid4().hex
        state=self.state
        with FileLock(self.root,'stage-'+identity).held(self.operations.lock_timeout_seconds):
            with state.transaction() as db:
                state.reserve(db,identity,self.budgets.max_input_bytes+3*self.budgets.max_manifest_bytes,
                    ['temporary/'+identity,'inputs/'+identity],identity,'stage')
            try:
                return self._stage(source,declaration=declaration,unverified_information=unverified_information,_image_id=identity)
            finally:
                # A remaining workspace means cleanup is unverified; retain its
                # reservation for explicit recovery rather than freeing capacity.
                if not (self.root/'temporary'/identity).exists():
                    with state.transaction() as db:
                        state.release(db,identity)

    def _stage(self, source, *, declaration=None, unverified_information=None, _image_id):
        source = safe_path(Path(source))
        if declaration is not None:
            declaration = Declaration.model_validate(declaration).model_copy(deep=True)
            if declaration.date_verified:
                raise PipelineError('UNTRUSTED_ASSERTION', 'User declarations cannot assert date verification.')
        before = source.stat()
        if not stat.S_ISREG(before.st_mode):
            raise PipelineError('UNSAFE_PATH', 'Input must be a regular file.')
        limit = min(self.budgets.max_input_bytes, self.budgets.raster.max_file_bytes)
        if before.st_size > limit:
            raise PipelineError('SIZE_LIMIT', 'Input exceeds staging byte budget.')
        if shutil.disk_usage(self.root).free < before.st_size + self.budgets.warp.min_free_disk_bytes:
            raise PipelineError('DISK_RESERVE', 'Insufficient staging disk space including reserve.')
        suffix = source.suffix.lower()
        if suffix not in ('.tif','.tiff','.png','.jpg','.jpeg'):
            raise PipelineError('UNSUPPORTED_FORMAT', 'Unsupported input suffix.')
        image_id = _image_id
        temporary = inside(self.root, self.root/'temporary'/image_id)
        final = self.input_directory(image_id)
        temporary.mkdir()
        copied = temporary/('content'+suffix)
        started = time.monotonic()
        deadline = started + self.budgets.timeout_seconds
        try:
            sha = hashlib.sha256()
            total = 0
            with source.open('rb') as src, copied.open('xb') as dst:
                if fingerprint(os.fstat(src.fileno())) != fingerprint(before):
                    raise PipelineError('SOURCE_CHANGED', 'Source replaced before ingestion.')
                while chunk := src.read(1024*1024):
                    total += len(chunk)
                    if total > limit:
                        raise PipelineError('SIZE_LIMIT', 'Source grew beyond staging budget.')
                    if time.monotonic()-started > self.budgets.timeout_seconds:
                        raise PipelineError('TIMEOUT', 'Streaming copy deadline exceeded.')
                    dst.write(chunk)
                    sha.update(chunk)
                dst.flush()
                os.fsync(dst.fileno())
                if fingerprint(os.fstat(src.fileno())) != fingerprint(before):
                    raise PipelineError('SOURCE_CHANGED', 'Source modified during ingestion.')
            safe_path(source)
            if fingerprint(source.stat()) != fingerprint(before) or digest(source, limit, deadline) != (sha.hexdigest(),total):
                raise PipelineError('SOURCE_CHANGED', 'Source changed while snapshotting.')
            if digest(copied, limit, deadline) != (sha.hexdigest(),total):
                raise PipelineError('INPUT_INTEGRITY', 'Copied bytes failed integrity check.')
            request = {'kind': 'stage', 'paths': [str(copied)], 'hashes': [sha.hexdigest()],
                'declarations': [declaration.model_dump(mode='json') if declaration else None],
                'benchmarks': self.benchmarks, 'budgets': self.budgets.model_dump(mode='json')}
            result = self.runner.run(request, temporary, deadline)
            validation = ValidationResult.model_validate(result['inspection'])
            product = self.products.get(sha.hexdigest())
            sensor = adapt_sensor(RasterMetadata.model_validate(result['declared']), product)
            manifest = InputManifest(image_id=image_id, original_filename_untrusted=source.name,
                relative_path=(final/copied.name).relative_to(self.root).as_posix(), sha256=sha.hexdigest(),
                file_bytes=total, staged_at=now(), file_metadata=validation.metadata,
                trusted_application_metadata=product, user_declaration=declaration,
                unverified_information=unverified_information or {}, sensor=sensor,
                unknown_fields=[k for k,v in sensor.fields.items() if v.source == 'unknown'],
                validation=validation.model_dump(mode='json', exclude_computed_fields=True))
            write_json(temporary/'manifest.json', manifest, self.budgets.max_manifest_bytes, self.key)
            if digest(copied, limit, deadline) != (manifest.sha256, manifest.file_bytes):
                raise PipelineError('INPUT_INTEGRITY', 'Snapshot changed during validation.')
            (temporary/'request.json').unlink()
            (temporary/'result.json').unlink()
            copied.chmod(stat.S_IREAD)
            if final.exists():
                raise PipelineError('ID_COLLISION', 'Refusing to replace an existing image.')
            # Same volume directory rename commits content and manifest together.
            temporary.rename(final)
            return manifest
        finally:
            remove_owned(self.root, temporary)
