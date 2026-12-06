"""Owner-scoped deletion of unreferenced uploads with a durable, signed intent."""
import re
import time
from backend.app.pipeline.files import PipelineError, inside, remove_owned
from backend.app.pipeline.locks import FileLock


def assert_live_assets(storage,db,ids):
    for identity in ids:
        if db.execute('SELECT 1 FROM records WHERE name=?',('image-deletion:'+identity,)).fetchone():
            storage.state.get(db,'image-deletion:'+identity)
            raise PipelineError('IMAGE_DELETED','This upload was deleted or is awaiting deletion cleanup.')
        if not db.execute('SELECT 1 FROM records WHERE name=?',('asset:'+identity,)).fetchone():
            raise PipelineError('NOT_FOUND','Image not found.')
        storage.state.get(db,'asset:'+identity)


def delete_image(service,identity):
    if not re.fullmatch('[0-9a-f]{32}',identity):raise PipelineError('NOT_FOUND','Image not found.')
    s=service.storage;state=s.state;name='image-deletion:'+identity
    with FileLock(s.root,'delete-'+identity).held(s.operations.lock_timeout_seconds):
        with state.transaction() as db:
            existing=db.execute('SELECT 1 FROM records WHERE name=?',(name,)).fetchone()
            if existing:
                record=state.get(db,name)
                if record['status']=='deleted':return {'image_id':identity,'status':'deleted','already_deleted':True}
            else:
                assert_live_assets(s,db,[identity])
                # Same DB admission lock as plan publication/job submission. Refuse
                # every retained reference, including completed/retired preview jobs.
                plans=state.records(db,'plan:');jobs=state.records(db,'job:')
                if any(identity in p.get('input_hashes',{}) for _,p in plans) or any(identity in j['parameters']['image_ids'] for _,j in jobs):
                    raise PipelineError('IMAGE_REFERENCED','This image is referenced by a saved plan or job. Historical evidence is protected; deletion is blocked.')
                manifest,_=s.load(identity)
                record={'image_id':identity,'status':'deleting','sha256':manifest.sha256,'file_bytes':manifest.file_bytes,'requested_at':time.time()}
                state.put(db,name,record);state.event(db,'image_delete_requested',identity,sha256=manifest.sha256)
        # Intent commits first. A crash/partial cleanup keeps this image inaccessible
        # and retryable; never report success until directory removal is confirmed.
        folder=inside(s.root,s.input_directory(identity))
        try:remove_owned(s.root,folder)
        except OSError as exc:raise PipelineError('IMAGE_DELETE_PENDING','Deletion cleanup is incomplete. Retry Delete Image; the image cannot be used meanwhile.') from exc
        if folder.exists():raise PipelineError('IMAGE_DELETE_PENDING','Deletion cleanup is incomplete.')
        with state.transaction() as db:
            current=state.get(db,name)
            state.put(db,name,{**current,'status':'deleted','completed_at':time.time()})
            db.execute('DELETE FROM records WHERE name=?',('asset:'+identity,))
            state.event(db,'image_deleted',identity,sha256=current['sha256'])
        return {'image_id':identity,'status':'deleted','already_deleted':False}
