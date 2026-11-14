import hashlib
import io
import zipfile
import httpx
import pytest
from backend.app.ai.provisioning import acquire,inspect_archive,validate_url,discover
from backend.app.pipeline.files import PipelineError

def archive(name='weights.safetensors',data=b'software-fixture-not-a-model'):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as z:z.writestr(name,data)
    return stream.getvalue(),hashlib.sha256(data).hexdigest()

def test_quarantine_hash_and_no_approval(tmp_path):
    data,sha=archive();transport=httpx.MockTransport(lambda r:httpx.Response(200,content=data))
    folder,report=acquire('https://storage.googleapis.com/test',tmp_path,'weights.safetensors',sha,transport=transport)
    assert report['checkpoint_sha256']==sha and report['approved'] is False and report['runtime_verified'] is False
    assert report['archive_sha256']==hashlib.sha256(data).hexdigest()
    assert (folder/'external.zip').read_bytes()==data
    assert not (folder/'weights.safetensors').exists()

@pytest.mark.parametrize('url',['http://storage.googleapis.com/a','https://evil.test/a','https://storage.googleapis.com.evil.test/a','https://user:secret@storage.googleapis.com/a','https://127.0.0.1/a'])
def test_provisioning_host_allowlist(url):
    with pytest.raises(PipelineError):validate_url(url)

@pytest.mark.parametrize('name',['../weights.safetensors','C:/weights.safetensors','dir\\weights.safetensors'])
def test_archive_traversal_rejected(tmp_path,name):
    data,sha=archive(name);p=tmp_path/'bad.zip';p.write_bytes(data)
    with pytest.raises(PipelineError):inspect_archive(p,name,sha)

def test_mismatch_and_download_budget_preserve_unapproved_failure(tmp_path):
    data,sha=archive();transport=httpx.MockTransport(lambda r:httpx.Response(200,content=data))
    for maximum,expected in [(10,sha),(10000,'0'*64)]:
        with pytest.raises(PipelineError):acquire('https://storage.googleapis.com/test',tmp_path,'weights.safetensors',expected,maximum_bytes=maximum,transport=transport)
    assert len(list(tmp_path.glob('*/FAILED.txt')))==2

def test_no_credentials_no_network(tmp_path,monkeypatch):
    for name in ['KAGGLE_API_TOKEN','KAGGLE_USERNAME','KAGGLE_KEY']:monkeypatch.delenv(name,raising=False)
    monkeypatch.setenv('KAGGLE_CONFIG_DIR',str(tmp_path))
    with pytest.raises(PipelineError) as exc:discover(1)
    assert exc.value.code=='KAGGLE_AUTH_REQUIRED'
