import hashlib
import secrets
from fastapi.testclient import TestClient
from backend.app.api import create_app
from backend.app.pipeline.files import PipelineError
import pytest


@pytest.mark.parametrize('code,phrase',[('CORRUPT_RASTER','not a readable TIFF'),('INPUT_NODATA','valid-data crop'),('INTERNAL_PRIVATE','local operator log')])
def test_public_errors_are_useful_without_leaking_paths(tmp_path,code,phrase):
    token=secrets.token_urlsafe(32)
    app=create_app(tmp_path/'users',secrets.token_bytes(32),{hashlib.sha256(token.encode()).hexdigest():'alice'})
    @app.get('/test-error')
    def fail():raise PipelineError(code,'PRIVATE C:/secret/file.tif')
    with TestClient(app) as c:
        r=c.get('/test-error')
        assert r.status_code==409 and phrase in r.json()['error']['message']
        assert 'PRIVATE C:' not in r.text


def test_corrupt_upload_rejected_with_explanation_and_no_enrollment(tmp_path):
    token=secrets.token_urlsafe(32)
    app=create_app(tmp_path/'users',secrets.token_bytes(32),{hashlib.sha256(token.encode()).hexdigest():'alice'})
    h={'authorization':'Bearer '+token,'x-raster-extension':'.tif'}
    with TestClient(app) as c:
        r=c.post('/api/images',headers=h,content=b'not a tiff')
        assert r.status_code==409 and r.json()['error']['code']=='CORRUPT_RASTER'
        assert 'not a readable TIFF' in r.text
        assert c.get('/api/images',headers=h).json()==[]
