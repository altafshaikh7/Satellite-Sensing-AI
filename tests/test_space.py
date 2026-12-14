"""Exercise the Space boundary with real FastAPI and offline raster operations."""
import asyncio
import hashlib
import secrets
import time

from fastapi.testclient import TestClient
import pytest

from backend.app.space import CHUNK, Space
from test_application import raster_bytes


@pytest.fixture
def cloud(tmp_path):
    secret = secrets.token_hex(32)
    app = Space(tmp_path/'store', secrets.token_bytes(32),
                {'a'*64:'alice', 'b'*64:'bob'}, secret)
    with TestClient(app, headers={'x-sq-owner':'a'*64, 'x-sq-bridge':secret}) as client:
        yield app, client


def test_cloud_rejects_untrusted_requests(cloud):
    app, c = cloud
    assert c.get('/healthz').status_code == 200
    assert c.get('/readyz').status_code == 503
    assert c.get('/api/status', headers={'x-sq-bridge':'invalid'}).status_code == 403
    assert c.get('/api/status', headers={'x-sq-owner':'unknown'}).status_code == 401
    assert c.post('/api/session/bootstrap').status_code == 403
    assert c.get('/monitor/gradio_api/file=data').status_code == 403
    assert c.post('/api/images', content=b'bad').status_code == 415
    assert c.post('/api/plans', content=b' '*16385).status_code == 413
    app.core.events['alice'].extend([time.monotonic()]*240)
    assert c.get('/api/images').status_code == 429
    assert c.get('/api/images', headers={'x-sq-owner':'b'*64}).status_code == 200


def test_chunks_and_job_polling(cloud, raster_bytes):
    app, c = cloud
    # Trailing TIFF padding exercises the real relay size boundary.
    data = raster_bytes + bytes(CHUNK)
    name = secrets.token_hex(16)

    def part(offset, owner='a'):
        return c.post('/api/images', headers={
            'x-sq-owner':owner*64, 'content-type':'application/octet-stream',
            'x-raster-extension':'.tif','x-sq-part':f'{name}:{offset}:{len(data)}'
        }, content=data[offset:offset+CHUNK])

    assert part(CHUNK).status_code == 409
    assert part(0).status_code == 202
    assert part(CHUNK, 'b').status_code == 409
    assert c.get('/api/images').json() == []
    uploaded = part(CHUNK)
    assert uploaded.status_code == 201
    assert uploaded.json()['sha256'] == hashlib.sha256(data).hexdigest()
    assert not app.parts
    ident = uploaded.json()['image_id']
    assert c.get(f'/api/images/{ident}/download').content == data
    assert c.get(f'/api/images/{ident}/preview').status_code == 200
    plan = c.post('/api/plans', json={'image_ids':[ident], 'question':'Inspect metadata'}).json()
    assert plan['status'] == 'ready'
    aid = c.post('/api/plans/'+plan['plan_id']+'/submit').json()['analysis_id']
    path = '/api/analyses/'+aid
    other = {'x-sq-owner':'b'*64}
    assert c.post(path+'/run', headers=other).status_code == 404
    assert c.post(path+'/run').status_code == 202
    for _ in range(300):
        result = c.get(path+'/run')
        if result.status_code != 202:
            break
        time.sleep(.1)
    assert result.status_code == 200
    assert result.json()['steps'][0]['result']['success']
    assert c.get(path+'/report').json()['analysis_id'] == aid
    assert c.get(path+'/report', headers=other).status_code == 404
    assert c.get(path+'/run', headers=other).status_code == 404


def test_expired_transfer_and_capacity(cloud):
    app, c = cloud
    part = {'x-sq-part':'d'*32+f':0:{CHUNK+1}'}
    async def begin():
        assert app.assemble('alice', part, bytes(CHUNK)).status_code == 202
        deadline = app.parts['alice'][0]
        app.expire('alice', deadline-1)
        assert 'alice' in app.parts
        app.expire('alice', deadline)
        assert not app.parts
        assert app.assemble('alice', part, bytes(CHUNK)).status_code == 202
    asyncio.run(begin())
    _, key, data = app.parts['alice']
    app.parts['alice'] = (0, key, data)
    assert app.assemble('alice', {'x-sq-part':'d'*32+f':{CHUNK}:{CHUNK+1}'}, b'a').status_code == 409
    assert not app.parts
    app.running = ('bob', 'b'*32)
    assert c.post('/api/images', content=b'x').status_code == 429
    assert c.post('/api/analyses/'+'a'*32+'/run').status_code == 429
