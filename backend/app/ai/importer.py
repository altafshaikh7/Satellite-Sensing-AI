"""Operator-only data artifact import. No archive extraction or code loading."""
import hashlib
import stat
import time
import uuid
from pathlib import Path
from backend.app.schemas.models import ModelMetadata,RegistrationApproval
from backend.app.pipeline.files import inside,safe_path,remove_owned,PipelineError,digest
from backend.app.pipeline.locks import FileLock
from .registry import ModelRegistry,inspect_artifacts


def import_model(storage,source,metadata,approval):
    card=ModelMetadata.model_validate(metadata)
    approval=RegistrationApproval.model_validate(approval)
    if not approval.license_reviewed:raise PipelineError('UNTRUSTED_MODEL','Operator source/license review required.')
    source=safe_path(Path(source));registry=ModelRegistry(storage)
    target=registry.directory(card.model_id,card.version)
    identity=uuid.uuid4().hex;temporary=inside(storage.root,storage.root/'temporary'/identity)
    amount=sum(f.bytes for f in card.files)+storage.budgets.max_manifest_bytes
    token=hashlib.sha256((card.model_id+'@'+card.version).encode()).hexdigest()[:32]
    with FileLock(storage.root,'model-'+token).held(storage.operations.lock_timeout_seconds), FileLock(storage.root,'stage-'+identity).held():
        if target.exists() or registry.status(card.model_id,card.version)['registered']:raise PipelineError('MODEL_VERSION_CONFLICT','Model location/version already exists.')
        with storage.state.transaction() as db:
            storage.state.reserve(db,identity,amount,['temporary/'+identity,'inputs/'+identity],identity,'stage')
        moved=False
        try:
            temporary.mkdir();deadline=time.monotonic()+storage.budgets.timeout_seconds
            for item in card.files:
                origin=inside(source,source/item.path);destination=inside(temporary,temporary/item.path)
                if digest(origin,item.bytes,deadline)!=(item.sha256,item.bytes):raise PipelineError('MODEL_INTEGRITY','Source artifact mismatch.')
                destination.parent.mkdir(parents=True,exist_ok=True)
                total=0
                with origin.open('rb') as src,destination.open('xb') as dst:
                    while chunk:=src.read(1024*1024):
                        total+=len(chunk)
                        if total>item.bytes or time.monotonic()>deadline:raise PipelineError('MODEL_IMPORT_LIMIT','Import exceeded size/time budget.')
                        dst.write(chunk)
                if digest(origin,item.bytes,deadline)!=(item.sha256,item.bytes):raise PipelineError('MODEL_INTEGRITY','Source changed during import.')
            inspect_artifacts(card,temporary,deadline=deadline)
            for item in card.files:(temporary/item.path).chmod(stat.S_IREAD)
            target.parent.mkdir(exist_ok=True)
            temporary.rename(target);moved=True
            # An interrupted import may leave unregistered bytes. Never auto-enable
            # or overwrite them; operator reconciliation must inspect their hashes.
            with storage.state.transaction() as db:storage.state.release(db,identity)
            return registry.register(card,approval)
        except BaseException:
            if moved and not registry.status(card.model_id,card.version)['registered']:remove_owned(storage.root,target)
            raise
        finally:
            remove_owned(storage.root,temporary)
            with storage.state.transaction() as db:
                if db.execute('SELECT 1 FROM records WHERE name=?',('reservation:'+identity,)).fetchone():storage.state.release(db,identity)
