"""Private release gates. Actual TLS and trained inventories need the operator smoke run."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import secrets
import time

from fastapi.testclient import TestClient
import pytest

from backend.app.api import create_app
from backend.app.deployment import PrivateGateway, ORIGIN
from backend.app.pipeline.files import PipelineError
from backend.app.recovery import transfer
from test_application import raster_bytes


@pytest.fixture
def gateway(tmp_path):
    return PrivateGateway(tmp_path/'users', secrets.token_bytes(32),
                          {'a'*64: 'alice', 'b'*64: 'bob'}, None)


def browser(gateway, name='a'):
    client = TestClient(gateway, base_url=ORIGIN,
                        headers={'Origin': ORIGIN, 'X-SatQuery-Request': '1'})
    client.app_state['leaf'] = name * 64
    return client


@pytest.mark.parametrize('header,value', [
    ('Origin', 'https://example.org'), ('Host', 'localhost'),
    ('Authorization', 'Bearer untrusted'), ('Cookie', 'x=1'),
    ('Sec-Fetch-Site', 'cross-site'), ('X-SatQuery-Request', '0'),
    ('Transfer-Encoding', 'chunked')
])
def test_gateway_rejects_ambiguous_identity(gateway, header, value):
    assert browser(gateway).get('/api/images', headers={header:value}).status_code == 403


def test_private_health_and_capacity(gateway):
    c = browser(gateway)
    assert c.get('/healthz').status_code == 200
    assert c.get('/readyz').status_code == 503
    assert browser(gateway, 'c').get('/healthz').status_code == 403
    assert TestClient(gateway, base_url=ORIGIN).get(
        '/healthz', headers={'X-Verified-Certificate': 'a'*64}).status_code == 403
    assert c.post('/api/session/bootstrap').status_code == 403
    gateway.busy = True
    assert c.post('/api/analyses/abc/run').status_code == 429
    gateway.events['alice'].extend([time.monotonic()] * 360)
    assert c.get('/healthz').status_code == 429
    assert browser(gateway, 'b').get('/healthz').status_code == 200


def test_private_tiff_tenant_boundary(gateway, raster_bytes):
    c = browser(gateway)
    headers = {'X-Raster-Extension': '.tif', 'Content-Type': 'application/octet-stream'}
    assert c.post('/api/images', content=raster_bytes).status_code == 415
    for size, expected in [(len(raster_bytes)+1, 400), (32*1024**2+1, 413)]:
        assert c.post('/api/images', content=raster_bytes, headers={
            **headers, 'Content-Length':str(size)}).status_code == expected
    res = c.post('/api/images', content=raster_bytes, headers=headers)
    assert res.status_code == 201
    asset = res.json()
    assert asset['sha256'] == hashlib.sha256(raster_bytes).hexdigest()
    path = '/api/images/' + asset['image_id'] + '/download'
    assert c.get(path).content == raster_bytes
    other = browser(gateway, 'b')
    assert other.get('/api/images').json() == []
    assert other.get(path).status_code == 404


def test_concurrent_owner_transactions(gateway):
    def increment(i):
        state = gateway.app.state.service_for(('alice', 'bob')[i % 2]).storage.state
        with state.transaction() as db:
            count = state.get(db, 'counter')['count']
            state.put(db, 'counter', {'count':count+1})
        with state.transaction(read_only=True) as db:
            assert state.get(db, 'counter')['count'] > count
    for user in gateway.tokens:
        state = gateway.app.state.service_for(user).storage.state
        with state.transaction() as db:
            state.put(db, 'counter', {'count':0})
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(increment, range(80)))
    for user in gateway.tokens:
        state = gateway.app.state.service_for(user).storage.state
        with state.transaction(read_only=True) as db:
            assert state.get(db, 'counter') == {'count':40}


def test_exclusive_server_and_recovery(tmp_path):
    root, snapshot = tmp_path/'users', tmp_path/'backup'
    key = secrets.token_bytes(32)
    def app():
        return create_app(root, key, {'a'*64:'alice'}, exclusive=True)
    server = app()
    with TestClient(server):
        storage = server.state.service_for('alice').storage
        marker = storage.root/'test.bin'
        marker.write_bytes(secrets.token_bytes(20))
        original = marker.read_bytes()
        with pytest.raises(PipelineError, match='owned'):
            with TestClient(app()):
                pytest.fail('Second server admitted')
        with pytest.raises(PipelineError, match='owned'):
            transfer(root, snapshot, key)
    transfer(root, snapshot, key)
    with pytest.raises(ValueError):
        transfer(root, snapshot, key, restore=True)
    root.rename(tmp_path/'saved')
    with pytest.raises(ValueError):
        transfer(root, snapshot, secrets.token_bytes(32), restore=True)
    transfer(root, snapshot, key, restore=True)
    assert marker.read_bytes() == original
    assert app().state.service_for('alice').storage.state.initialized
    root.rename(tmp_path/'restored')
    (snapshot/'data'/'alice'/'test.bin').write_bytes(b'corrupt')
    with pytest.raises(ValueError, match='mismatch'):
        transfer(root, snapshot, key, restore=True)
    assert not root.exists()
