"""Local launch boundary tests; synthetic credentials/data only."""
import hashlib
import secrets
import subprocess
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.app.api import create_app
from backend.app.local_sessions import COOKIE

ORIGIN='http://127.0.0.1'
HEADERS={'origin':ORIGIN,'x-satquery-request':'1'}
@pytest.fixture
def local(tmp_path):
    token=secrets.token_urlsafe(32)
    app=create_app(tmp_path/'users',secrets.token_bytes(32),{hashlib.sha256(token.encode()).hexdigest():'alice'})
    app.state.local_sessions.enabled=True
    with TestClient(app,base_url=ORIGIN,client=('127.0.0.1',1234)) as client:
        yield app,client,token

def launch(app,client):
    ticket=app.state.local_sessions.issue('alice')
    response=client.post('/api/session/bootstrap',json={'ticket':ticket},headers=HEADERS)
    assert response.status_code==200
    return ticket,response

def test_cookie_launch_replay_logout(local):
    app,c,_=local;ticket,response=launch(app,c)
    cookie=response.headers['set-cookie'].lower()
    assert 'httponly' in cookie and 'samesite=strict' in cookie and 'path=/api' in cookie
    assert c.get('/api/status',headers=HEADERS).status_code==200
    assert c.post('/api/session/bootstrap',json={'ticket':ticket},headers=HEADERS).status_code==401
    assert c.post('/api/session/logout',headers=HEADERS).status_code==200
    assert c.get('/api/status',headers=HEADERS).status_code==401

@pytest.mark.parametrize('headers',[{}, {'origin':ORIGIN},{'x-satquery-request':'1'}, {**HEADERS,'sec-fetch-site':'cross-site'},{**HEADERS,'origin':'https://evil.example'}])
def test_bootstrap_csrf_denied(local,headers):
    app,c,_=local;ticket=app.state.local_sessions.issue('alice')
    assert c.post('/api/session/bootstrap',json={'ticket':ticket},headers=headers).status_code==403
    assert c.post('/api/session/bootstrap',json={'ticket':ticket},headers=HEADERS).status_code==200

def test_cookie_read_requires_custom_header_and_invalid_bearer_never_falls_back(local):
    app,c,_=local;launch(app,c)
    assert c.get('/api/images').status_code==403
    assert c.get('/api/images',headers={**HEADERS,'authorization':'Bearer '+'x'*40}).status_code==401
    assert c.get('/api/images',headers=HEADERS).json()==[]

def test_disabled_and_remote_launch(local):
    app,c,token=local;ticket=app.state.local_sessions.issue('alice')
    app.state.local_sessions.enabled=False
    assert c.post('/api/session/bootstrap',json={'ticket':ticket},headers=HEADERS).status_code==403
    assert c.get('/api/status',headers={'authorization':'Bearer '+token}).status_code==200
    app.state.local_sessions.enabled=True
    with TestClient(app,base_url=ORIGIN,client=('192.0.2.4',1234)) as remote:
        assert remote.post('/api/session/bootstrap',json={'ticket':ticket},headers=HEADERS).status_code==403

def test_expiry_and_no_plaintext_storage(local):
    app,c,_=local;ticket,response=launch(app,c);sessions=app.state.local_sessions
    assert ticket not in str(sessions.tickets)
    cookie=c.cookies.get(COOKIE);assert cookie not in sessions.sessions
    digest=sessions.fingerprint(cookie);sessions.sessions[digest]=('alice',0)
    assert c.get('/api/status',headers=HEADERS).status_code==401
    expired=sessions.issue('alice');sessions.tickets[sessions.fingerprint(expired)]=('alice',0)
    assert c.post('/api/session/bootstrap',json={'ticket':expired},headers=HEADERS).status_code==401

def test_owner_cannot_be_chosen_in_request(local):
    app,c,_=local;ticket=app.state.local_sessions.issue('alice')
    assert c.post('/api/session/bootstrap',json={'ticket':ticket,'user':'bob'},headers=HEADERS).status_code==422
    with pytest.raises(ValueError):app.state.local_sessions.issue('bob')

def test_missing_config_friendly(tmp_path):
    result=subprocess.run([sys.executable,'-m','backend.app.local','serve','--config',str(tmp_path/'missing.json')],capture_output=True,text=True,timeout=30)
    assert result.returncode!=0 and 'configuration is missing' in result.stderr
    assert 'Traceback' not in result.stderr

@pytest.mark.parametrize('name',['..%2Fscene.tif','C%3A%5Cscene.tif','%FF.tif','scene%00.tif'])
def test_upload_display_name_rejects_unsafe(local,name):
    _,c,token=local
    response=c.post('/api/images',content=b'invalid raster',headers={'authorization':'Bearer '+token,'content-type':'application/octet-stream','x-raster-extension':'.tif','x-raster-name':name})
    assert response.status_code==422

def test_filename_preserved_without_controlling_storage_path(local):
    import numpy as np
    from rasterio.io import MemoryFile
    from rasterio.transform import from_origin
    app,c,token=local
    with MemoryFile() as mem:
        with mem.open(driver='GTiff',width=4,height=4,count=1,dtype='uint8',crs='EPSG:32643',transform=from_origin(500000,2000000,10,10)) as raster:raster.write(np.ones((1,4,4),dtype='uint8'))
        content=mem.read()
    response=c.post('/api/images',content=content,headers={'authorization':'Bearer '+token,'content-type':'application/octet-stream','x-raster-extension':'.tif','x-raster-name':'Survey%20A.tif'})
    assert response.status_code==201,response.text
    asset=response.json();assert asset['display_name']=='Survey A.tif'
    assert c.get('/api/images',headers={'authorization':'Bearer '+token}).json()[0]['display_name']=='Survey A.tif'
    assert c.get('/api/images/'+asset['image_id'],headers={'authorization':'Bearer '+token}).json()['display_name']=='Survey A.tif'
    assert asset['original_filename_untrusted']!='Survey A.tif'

def test_launch_owner_isolation(tmp_path):
    first,second=secrets.token_urlsafe(32),secrets.token_urlsafe(32)
    app=create_app(tmp_path/'users',secrets.token_bytes(32),{hashlib.sha256(first.encode()).hexdigest():'alice',hashlib.sha256(second.encode()).hexdigest():'bob'})
    app.state.local_sessions.enabled=True
    with TestClient(app,base_url=ORIGIN,client=('127.0.0.1',1234)) as c:
        launch(app,c)
        assert c.get('/api/status',headers=HEADERS).status_code==200
        assert set(p.name for p in (tmp_path/'users').iterdir())=={'alice'}
        assert c.get('/api/status',headers={'authorization':'Bearer '+second}).status_code==200
        assert set(p.name for p in (tmp_path/'users').iterdir())=={'alice','bob'}
