"""Offline transport contract tests. No network, provider quota or production data."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import secrets
from threading import Lock
import time
from types import SimpleNamespace

import numpy as np
import pytest
from cryptography.exceptions import InvalidTag
from fastapi.testclient import TestClient
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from backend.app.hub_store import HubStore
from backend.app.vault import SnapshotStore
from deploy.native.service import DurableSpace


class MemoryHub:
    namespace = ['testing/objects','testing/index']

    def __init__(self):
        self.objects = {}
        self.history = [None]
        self.lock = Lock()

    def head(self):
        return len(self.history), self.history[-1]

    def exists(self, name):
        return name in self.objects

    def put(self, name, data):
        self.objects[name] = data

    def read(self, name):
        return self.objects[name]

    def publish(self, expected, data):
        with self.lock:
            if self.head()[0] != expected:
                raise ValueError('stale')
            self.history.append(data)
            return self.head()[0]


@pytest.fixture
def replica(tmp_path):
    hub = MemoryHub()
    root = tmp_path/'users'
    vault_key, state_key = secrets.token_bytes(32), secrets.token_bytes(32)
    bridge, owner = secrets.token_hex(32), secrets.token_hex(32)

    def open_store(initial=False):
        store = SnapshotStore(hub, vault_key, root)
        if not initial:
            store.load()
        app = DurableSpace(store, state_key, {owner:'alice'}, bridge)
        app.core.app.state.service_for('alice')
        if initial:
            store.load(bootstrap=True)
        return TestClient(app, headers={'x-sq-owner':owner,'x-sq-bridge':bridge})

    return hub, root, vault_key, open_store


def raster():
    with MemoryFile() as mem:
        with mem.open(driver='GTiff', width=8, height=8, dtype='uint16', count=3,
                      crs='EPSG:32643', transform=from_origin(500000,2000000,10,10)) as f:
            f.write(np.ones((3,8,8),dtype='uint16'))
            f.update_tags(MODALITY='optical',ACQUISITION_DATE='2025-01-01')
            for i, name in enumerate(['red','green','blue'],1):
                f.set_band_description(i,name)
        return mem.read()


def upload(c):
    return c.post('/api/images', content=raster(), headers={
        'Content-Type':'application/octet-stream', 'X-Raster-Extension':'.tif'})


def test_cold_restore_with_real_job(replica):
    hub, root, _, start = replica
    with start(True) as c:
        image = upload(c)
        assert image.status_code == 201
        identity = image.json()['image_id']
        plan = c.post('/api/plans', json={'image_ids':[identity], 'question':'Inspect metadata'}).json()
        record = c.post('/api/plans/'+plan['plan_id']+'/submit').json()
        base = '/api/analyses/'+record['analysis_id']
        assert c.post(base+'/run').status_code == 202
        for _ in range(200):
            if c.get(base+'/run').status_code == 200:
                break
            time.sleep(.1)
        report = c.get(base+'/report').json()
        assert report['steps'][0]['result']['success']
        assert len(hub.history) == 6
        for message in [*hub.objects.values(), *hub.history[1:]]:
            assert b'SQLite format' not in message and b'Inspect metadata' not in message
            assert identity.encode() not in message
    root.rename(root.with_name('original'))
    with start() as c:
        assert c.get(base+'/report').json() == report
        assert c.get('/api/images/'+identity+'/download').content == raster()
        before = hub.head()[0]
        assert c.get('/api/images/'+identity+'/preview').status_code == 200
        assert hub.head()[0] == before + 1
    with start() as c:
        assert c.get(base).json()['analysis_id'] == record['analysis_id']


def test_conflict_and_failed_write_fence(replica):
    hub, root, key, start = replica
    with start(True) as c:
        hub.history.append(hub.history[-1])
        assert upload(c).status_code == 503
        assert c.get('/api/status').status_code == 503
    with pytest.raises(ValueError, match='Divergent'):
        SnapshotStore(hub, key, root).load()


def test_corrupt_ciphertext_and_wrong_key(replica):
    hub, root, key, start = replica
    with start(True):
        pass
    root.rename(root.with_name('saved'))
    with pytest.raises(InvalidTag):
        SnapshotStore(hub, secrets.token_bytes(32), root).load()
    name = next(iter(hub.objects))
    block = hub.objects[name]
    hub.objects[name] = bytes(len(block))
    with pytest.raises(InvalidTag):
        start()
    assert not root.exists()
    hub.objects[name] = block
    hub.history[-1] = bytes(len(hub.history[-1]))
    with pytest.raises(InvalidTag):
        start()
    assert not root.exists()


def test_two_publications_only_one_wins(replica):
    hub, root, key, start = replica
    with start(True):
        pass
    writers = [SnapshotStore(hub,key,root) for _ in range(2)]
    for writer in writers:
        writer.load()

    def publish(writer):
        try:
            writer.save()
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(publish,writers)) == [False, True]
    assert len(hub.history) == 3


def test_large_files_and_occupied_destination(replica):
    hub, root, key, start = replica
    with start(True) as c:
        extra = root/'alice'/'extra.tif'
        payload = secrets.token_bytes(8*1024**2+2)
        extra.write_bytes(payload)
        c.app.snapshots.save()
        count = len(hub.objects)
        c.app.snapshots.save()
        assert len(hub.objects) == count
    with pytest.raises(ValueError):
        SnapshotStore(hub, key, root).load(bootstrap=True)
    root.rename(root.with_name('saved'))
    with start():
        assert hashlib.sha256(extra.read_bytes()).digest() == hashlib.sha256(payload).digest()


@pytest.mark.parametrize('private,size', [(False,0),(True,1025)])
def test_hub_privacy_and_budget(private,size):
    api = SimpleNamespace(bucket_info=lambda b:SimpleNamespace(private=private,size=size),
                          repo_info=lambda *a,**kw:SimpleNamespace(private=True,sha='a'*40))
    with pytest.raises(ValueError,match='capacity'):
        HubStore(api,'testing/bucket','testing/index',1024)


def test_busy_service_checks_credentials_before_capacity(replica):
    hub, _, _, start = replica
    with start(True) as c:
        c.app.running = ('alice', '1'*32)
        try:
            assert c.post('/api/plans', headers={'x-sq-bridge':'invalid'}).status_code == 403
            assert c.post('/api/plans', headers={'x-sq-owner':'invalid'}).status_code == 401
            assert c.post('/api/plans').status_code == 429
            assert len(hub.history) == 2
        finally:
            c.app.running = None


def test_scrub_detects_damaged_backup_with_healthy_local_store(replica):
    remote, root, key, start = replica
    with start(True) as client:
        assert upload(client).status_code == 201
    store = SnapshotStore(remote, key, root)
    store.load()
    store.verify_remote()
    name = next(blocks[0] for blocks in store.mapping.values() if blocks)
    remote.objects[name] = bytes(len(remote.objects[name]))
    with pytest.raises(InvalidTag):
        store.verify_remote()
