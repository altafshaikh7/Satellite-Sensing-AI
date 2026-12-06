import secrets
import shutil
import sqlite3
import pytest
from backend.app.pipeline.storage import Storage
from backend.app.pipeline.relocation import rebind_empty_store
from backend.app.pipeline.files import PipelineError


def setup(tmp_path):
    key=secrets.token_bytes(32)
    old=tmp_path/'old';new=tmp_path/'new'
    storage=Storage(old,manifest_key=key);_=storage.state
    shutil.copytree(old,new)
    return key,old,new


def test_empty_relocation_preserves_identity_and_backup(tmp_path):
    key,old,new=setup(tmp_path)
    original=Storage(old,manifest_key=key).state.store_id
    with pytest.raises(PipelineError):_=Storage(new,manifest_key=key).state
    result=rebind_empty_store(new,key,old,tmp_path/'backup')
    assert result['records_preserved']==1
    assert Storage(new,manifest_key=key).state.store_id==original
    assert (tmp_path/'backup/state.sqlite3').is_file()
    assert Storage(old,manifest_key=key).state.store_id==original


def test_refuses_data_store(tmp_path):
    key,old,new=setup(tmp_path)
    (new/'inputs/valuable').write_bytes(b'preserve me')
    before=(new/'.control/state-format.json').read_bytes()
    with pytest.raises(PipelineError) as exc:rebind_empty_store(new,key,old,tmp_path/'backup')
    assert exc.value.code=='RELOCATION_NOT_EMPTY'
    assert (new/'.control/state-format.json').read_bytes()==before
    assert (new/'inputs/valuable').read_bytes()==b'preserve me'


def test_refuses_corrupt_authentication(tmp_path):
    key,old,new=setup(tmp_path)
    with sqlite3.connect(new/'.control/state.sqlite3') as db:db.execute('UPDATE records SET mac=?',('0'*64,))
    with pytest.raises(PipelineError) as exc:rebind_empty_store(new,key,old,tmp_path/'backup')
    assert exc.value.code=='STATE_INTEGRITY'
    assert not (tmp_path/'backup').exists()
