"""Private Linux CPU service. Run only via main() on the loopback TLS listener."""
import argparse
from collections import deque
import hashlib
import os
from pathlib import Path
import re
import secrets
import shutil
import ssl
import stat
import time

from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
import uvicorn
from uvicorn.protocols.http.h11_impl import H11Protocol

from .api import create_app
from .pipeline.files import canonical, load_signing_key, read_json, safe_path
from .schemas.pipeline import Budgets

# SHA-256 of the ordered file descriptors including original sizes and hashes.
INVENTORIES = {
    "satquery-cd-v1": "a7100715b0439d1f0321549f31a07661c22f0d2aaacb939b306418ab145bf980",
    "satquery-fusion-v1": "073a469f50c4882e581a67e0a249c5f3334504d896693e9033ee583da5fa7d6d",
    "satquery-sar-v1": "343e7a911a49bd1280019f9ed0afee2e4dc94c48c4c61304564f2d66adb9e3e9",
    "satquery_cdvqa_v1": "eac553ce091da0333c48d3004a4e1ad6f150682eaf7f0ec7c0c2dd72ec9a7314",
    "satquery_optical_v4": "78c9cd294c0c5ab0b969e5c4d9fbf74bf329b02b40c5fb0a85d75bf637816796"
}
MODELS = set(INVENTORIES)
HOST = '127.0.0.1:8443'
ORIGIN = 'https://' + HOST


class ClientTLS(H11Protocol):
    """Only the transport can supply identity. Never read a certificate header."""
    def connection_made(self, transport):
        super().connection_made(transport)
        tls = transport.get_extra_info('ssl_object')
        cert = tls and tls.getpeercert(binary_form=True)
        if not cert or tls.context.verify_mode != ssl.CERT_REQUIRED:
            transport.close()
            return
        # Uvicorn shares lifespan state. Copy it for this connection only.
        self.app_state = {**self.app_state, 'leaf': hashlib.sha256(cert).hexdigest()}


def inventory(service):
    from .ai.fusion_release import verify
    with service.storage.state.transaction(read_only=True) as db:
        records = service.storage.state.records(db, 'model:')
    cards = [r['metadata'] for _, r in records]
    return (len(cards) == len(MODELS) and {c['model_id'] for c in cards} == MODELS
            and all(hashlib.sha256(canonical(c['files'])).hexdigest() == INVENTORIES[c['model_id']]
                    for c in cards)
            and len(verify()) == 31
            and all(service.registry.status(c['model_id'], c['version'])['available'] for c in cards)
            and shutil.disk_usage(service.storage.root).free >= 2 * 1024**3)


class PrivateGateway:
    """Single event loop. Certificate -> local principal, no browser bearer secret."""
    def __init__(self, root, key, users, web):
        if not users or any(not re.fullmatch('[0-9a-f]{64}', fp) for fp in users):
            raise ValueError('Require approved SHA-256 client certificate fingerprints')
        self.users = users
        self.tokens = {u: secrets.token_urlsafe(40) for u in users.values()}
        self.events = {u: deque() for u in self.tokens}
        self.busy = False
        self.app = create_app(root, key, {
            hashlib.sha256(t.encode()).hexdigest(): u for u, t in self.tokens.items()
        }, web_directory=web, exclusive=True, budgets=Budgets(
            max_input_bytes=32 * 1024**2, memory_bytes=6 * 1024**3,
            concurrency=1, timeout_seconds=300))

    def check(self):
        for user in self.tokens:
            if not inventory(self.app.state.service_for(user)):
                raise ValueError('Private model inventory or disk check failed')

    async def __call__(self, scope, receive, send):
        if scope['type'] == 'lifespan':
            return await self.app(scope, receive, send)
        h = Headers(scope=scope)
        user = self.users.get(scope.get('state', {}).get('leaf'))
        path = scope['path']
        write = scope['method'] not in ('GET', 'HEAD')

        async def reject(code):
            return await JSONResponse({'status': code}, status_code=code,
                                      headers={'Cache-Control': 'no-store'})(scope, receive, send)

        if not user or scope.get('scheme') != 'https':
            return await reject(403)
        if (h.getlist('host') != [HOST] or 'authorization' in h or 'cookie' in h
                or h.getlist('origin') not in ([[ORIGIN]] if write else [[], [ORIGIN]])
                or h.getlist('sec-fetch-site') not in ([], ['same-origin'], ['none'])
                or path.startswith('/api/session/') or 'transfer-encoding' in h):
            return await reject(403)
        if (write or path.startswith('/api/')) and h.getlist('x-satquery-request') != ['1']:
            return await reject(403)
        if write and path == '/api/images':
            if len(h.getlist('content-length')) != 1:
                return await reject(411)
            if h.getlist('content-type') != ['application/octet-stream']:
                return await reject(415)
        events = self.events[user]
        now = time.monotonic()
        while events and events[0] <= now - 60:
            events.popleft()
        if len(events) >= 360:
            return await reject(429)
        events.append(now)
        costly = (path.endswith(('/run', '/preview')) or path == '/readyz'
                  or (write and path == '/api/images'))
        if costly and self.busy:
            return await reject(429)
        if costly:
            self.busy = True
        try:
            if path in ('/healthz', '/readyz'):
                if write:
                    return await reject(405)
                if path == '/readyz':
                    try:
                        if not await run_in_threadpool(inventory, self.app.state.service_for(user)):
                            return await reject(503)
                    except (OSError, ValueError):
                        return await reject(503)
                return await JSONResponse({'status': 'ok'}, headers={
                    'Cache-Control': 'no-store'})(scope, receive, send)
            headers = [*scope['headers'], (b'authorization', b'Bearer ' + self.tokens[user].encode())]
            return await self.app({**scope, 'headers': headers}, receive, send)
        finally:
            if costly:
                self.busy = False


def private(path):
    path = safe_path(Path(path))
    info = path.stat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
        raise ValueError('Require service-owned private files and directories')
    return path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['check', 'serve'])
    args = parser.parse_args()
    if os.name != 'posix' or os.getuid() == 0 or os.environ.get('SATQUERY_DEVICE') != 'cpu':
        raise ValueError('Require non-root Linux service and explicit CPU mode')
    os.umask(0o077)
    cfg = read_json(private(os.environ['SATQUERY_DEPLOY_CONFIG']), 65536)
    if set(cfg) != {'root', 'signing_key', 'web', 'clients', 'cert', 'tls_key', 'ca'}:
        raise ValueError('Invalid private deployment settings')
    root = private(cfg['root'])
    web = safe_path(Path(cfg['web']))
    files = {k: private(cfg[k]) for k in ('signing_key', 'cert', 'tls_key', 'ca')}
    if (not (web/'index.html').is_file() or not (web/'_next').is_dir()
            or any(p.is_relative_to(web) or p.is_relative_to(root) for p in files.values())
            or root.is_relative_to(web) or web.is_relative_to(root)):
        raise ValueError('Require separate web export, private storage and secrets')
    gateway = PrivateGateway(root, load_signing_key(files['signing_key']), cfg['clients'], web)
    for name in gateway.tokens:
        control = safe_path(root/name/'.control')
        for item in ('state-format.json', 'state.sqlite3'):
            if not safe_path(control/item).is_file():
                raise ValueError('Missing provisioned state')
    gateway.check()
    config = uvicorn.Config(
        gateway, host='127.0.0.1', port=8443, http=ClientTLS, ws='none',
        proxy_headers=False, server_header=False, access_log=False, lifespan='on',
        interface='asgi3', limit_concurrency=32, timeout_keep_alive=5,
        timeout_graceful_shutdown=310, h11_max_incomplete_event_size=16384,
        ssl_certfile=str(files['cert']), ssl_keyfile=str(files['tls_key']),
        ssl_ca_certs=str(files['ca']), ssl_cert_reqs=ssl.CERT_REQUIRED)
    config.load()
    config.ssl.minimum_version = ssl.TLSVersion.TLSv1_2
    if args.action == 'serve':
        uvicorn.Server(config).run()


if __name__ == '__main__':
    main()
