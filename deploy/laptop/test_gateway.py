"""Exercise Node relay and gateway against a separate ephemeral FastAPI tenant."""
import hashlib
import os
from pathlib import Path
import secrets
import socket
import subprocess
import threading
import time

import numpy as np
import pytest
import rasterio
import uvicorn
from rasterio.transform import from_origin

from backend.app.api import create_app


@pytest.mark.parametrize('tunnel', ['ngrok', 'cloudflare', 'devtunnel'])
def test_laptop_bridge(tmp_path, tunnel):
    image = tmp_path / 'test.tif'
    with rasterio.open(image, 'w', driver='GTiff', width=8, height=8, count=3,
                       dtype='uint16', crs='EPSG:32643',
                       transform=from_origin(500000, 2000000, 10, 10)) as out:
        out.write(np.arange(192, dtype='uint16').reshape(3, 8, 8))
        out.update_tags(MODALITY='optical', ACQUISITION_DATE='2025-01-01')
        for i, name in enumerate(['red', 'green', 'blue'], 1):
            out.set_band_description(i, name)
    token = secrets.token_hex(32)
    app = create_app(tmp_path/'users', secrets.token_bytes(32),
                     {hashlib.sha256(token.encode()).hexdigest(): 'fixture'})
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        server = uvicorn.Server(uvicorn.Config(app, proxy_headers=False, ws='none',
                                              access_log=False, log_level='error'))
        thread = threading.Thread(target=server.run, kwargs={'sockets': [listener]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(.05)
            assert server.started
            env = {k: v for k, v in os.environ.items() if k.upper() in
                   {'PATH', 'WINDIR', 'SYSTEMROOT', 'TEMP', 'TMP', 'USERPROFILE'}}
            env.update(SQ_FIXTURE_TUNNEL=tunnel, SQ_FIXTURE_PORT=str(listener.getsockname()[1]),
                       SQ_FIXTURE_TOKEN=token, SQ_FIXTURE_PATH=str(image))
            child = subprocess.run(['node', '--test', '--test-reporter=tap', Path(__file__).with_name('gateway.test.mjs')],
                                   env=env, timeout=75, capture_output=True, text=True,
                                   encoding='utf8', errors='replace')
            assert child.returncode == 0, child.stdout + child.stderr
            assert '# pass 10' in child.stdout and '# skipped 0' in child.stdout
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            assert not thread.is_alive()
