"""Narrow operator repair for an EMPTY authenticated store after directory relocation."""
import hashlib
import hmac
import json
from pathlib import Path
import sqlite3

from .files import PipelineError,safe_path,read_json,write_json
from .locks import FileLock


def rebind_empty_store(root,key,old_root,backup):
    root=safe_path(Path(root));old_root=safe_path(Path(old_root));backup=safe_path(Path(backup))
    control=safe_path(root/'.control');marker_path=safe_path(control/'state-format.json')
    database=safe_path(control/'state.sqlite3')
    with FileLock(root,'initialize').held(10):
        marker=read_json(marker_path,8192,key)
        if marker.get('root')!=str(old_root) or marker.get('schema_version')!=1:
            raise PipelineError('STATE_INTEGRITY','Signed marker does not match the explicitly supplied old root.')
        if any(p.is_dir() and any(p.iterdir()) for p in root.iterdir() if p.name!='.control'):
            raise PipelineError('RELOCATION_NOT_EMPTY','Nonempty store requires a separate full migration; no data was modified.')
        with sqlite3.connect(database) as db:
            db.execute('BEGIN IMMEDIATE')
            rows=db.execute('SELECT name,payload,mac FROM records').fetchall()
            if len(rows)!=1 or rows[0][0]!='configuration':
                raise PipelineError('RELOCATION_NOT_EMPTY','Only an empty configuration-only store can use this repair.')
            name,payload,mac=rows[0]
            previous=str(old_root).encode()+b':state-v1:'+name.encode()+b'\0'+payload
            if not hmac.compare_digest(mac,hmac.new(key,previous,'sha256').hexdigest()):
                raise PipelineError('STATE_INTEGRITY','Old-root record authentication failed.')
            configuration=json.loads(payload)
            if configuration.get('store_id')!=marker.get('store_id'):
                raise PipelineError('STATE_INTEGRITY','Configuration and marker store identities differ.')
            backup.mkdir(parents=True,exist_ok=False)
            (backup/'state-format.json').write_bytes(marker_path.read_bytes())
            # Independent read connection captures the pre-update committed database.
            with sqlite3.connect(database) as original,sqlite3.connect(backup/'state.sqlite3') as saved:
                original.backup(saved)
            message=str(root.resolve()).encode()+b':state-v1:'+name.encode()+b'\0'+payload
            db.execute('UPDATE records SET mac=? WHERE name=?',(hmac.new(key,message,'sha256').hexdigest(),name))
            db.commit()
        # Cross-file commit is not atomic. The untouched backup permits restoration
        # if power/process interruption occurs before the new marker is published.
        write_json(marker_path,{**marker,'root':str(root.resolve())},8192,key)
    return {'rebound':True,'records_preserved':1,'store_id_preserved':True,'empty_store_only':True}
