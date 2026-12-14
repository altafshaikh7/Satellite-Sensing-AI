"""Private Space entry boundary. CPU execution only, one replica and one event loop."""
import asyncio
from collections import deque
import hmac
import json
import os
import re
import time

from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers
from starlette.requests import Request
from starlette.responses import JSONResponse

from .deployment import PrivateGateway, inventory, private
from .pipeline.files import PipelineError, safe_path

CHUNK = 3 * 1024**2
MAX = 32 * 1024**2
RUN = re.compile(r'/api/analyses/([0-9a-f]{32})/run')


def reply(status, code, **data):
    body = {'error': {'code': code}} if status >= 400 else {'status': code, **data}
    return JSONResponse(body, status, headers={'Cache-Control': 'no-store'})


class Space:
    """The provider authenticates the relay. SatQuery authenticates each owner separately."""
    def __init__(self, root, key, users, bridge):
        if not re.fullmatch('[a-f0-9]{64}', bridge) or len(users) > 16:
            raise ValueError('Require private relay secret and bounded owner list')
        self.core = PrivateGateway(root, key, users, None)
        self.bridge = bridge.encode()
        self.parts = {}
        self.task = None
        self.running = None
        self.failed = {}
        self.uploading = False
        self.starts = {u: deque() for u in self.core.tokens}

    async def execute(self, service, pair):
        try:
            await run_in_threadpool(service.run, pair[1])
        except Exception:
            # Do not expose exceptions, prompts, paths or credentials to clients or logs.
            self.failed[pair[0]] = pair[1]
        finally:
            self.running = None

    async def job(self, user, identity, method):
        service = self.core.app.state.service_for(user)
        pair = (user, identity)
        if self.running == pair:
            return reply(202, 'running')
        if method == 'GET':
            if self.failed.get(user) == identity:
                return reply(503, 'RUN_INTERRUPTED_CHECK_HISTORY')
            return JSONResponse(await run_in_threadpool(service.trace, identity),
                                headers={'Cache-Control': 'no-store'})
        if self.running or self.uploading:
            return reply(429, 'WORKER_BUSY')
        starts = self.starts[user]
        if len(starts) == 6 and starts[0] > time.monotonic()-60:
            return reply(429, 'RUN_LIMIT')
        self.running = pair
        try:
            await run_in_threadpool(service.record, 'analysis', identity)
            starts.append(time.monotonic())
            if len(starts) > 6:
                starts.popleft()
            self.failed.pop(user, None)
            self.task = asyncio.create_task(self.execute(service, pair))
            return reply(202, 'running')
        except BaseException:
            self.running = None
            raise

    async def __call__(self, scope, receive, send):
        if scope['type'] == 'lifespan':
            async def drain():
                event = await receive()
                if event['type'] == 'lifespan.shutdown' and self.task:
                    await self.task
                return event
            return await self.core.app(scope, drain, send)
        if scope['type'] != 'http':
            return await send({'type': 'websocket.close', 'code': 1008})
        try:
            response = await self.dispatch(scope, receive, send)
        except PipelineError as exc:
            response = reply(404 if exc.code == 'NOT_FOUND' else 409, 'REQUEST_UNAVAILABLE')
        except TimeoutError:
            response = reply(408, 'REQUEST_TIMEOUT')
        if response is not None:
            await response(scope, receive, send)

    async def dispatch(self, scope, receive, send):
        h = Headers(scope=scope)
        path, method = scope['path'], scope['method']
        if path == '/' and method == 'GET':
            return reply(200, 'private')
        for name in ('x-sq-bridge', 'x-sq-owner', 'content-length', 'content-type',
                     'x-raster-name', 'x-raster-extension', 'x-sq-part'):
            if len(h.getlist(name)) > 1:
                return reply(400, 'AMBIGUOUS_REQUEST')
        if not hmac.compare_digest(h.get('x-sq-bridge','').encode(), self.bridge):
            return reply(403, 'DENIED')
        user = self.core.users.get(h.get('x-sq-owner'))
        if not user:
            return reply(401, 'UNAUTHORIZED')
        if (not re.fullmatch(r'/api/[a-zA-Z0-9_/-]+|/healthz|/readyz|/monitor/', path)
                or path.startswith('/api/session/') or '//' in path
                or method not in ('GET', 'POST', 'DELETE')):
            return reply(403, 'DENIED')
        now = time.monotonic()
        events = self.core.events[user]
        while events and events[0] <= now-60:
            events.popleft()
        if len(events) >= 240:
            return reply(429, 'RATE_LIMIT')
        events.append(now)
        if path in ('/healthz', '/readyz'):
            if method != 'GET':
                return reply(405, 'READ_ONLY')
            if path == '/readyz' and not await run_in_threadpool(
                    inventory, self.core.app.state.service_for(user)):
                return reply(503, 'NOT_READY')
            return reply(200, 'ok', device='cpu')
        if path == '/monitor/' and method != 'GET':
            return reply(403, 'DENIED')
        run = RUN.fullmatch(path)
        if run and method in ('POST','GET'):
            return await self.job(user, run[1], method)
        upload = path == '/api/images' and method == 'POST'
        if upload and (self.uploading or self.running):
            return reply(429, 'WORKER_BUSY')
        if upload:
            self.uploading = True
        try:
            return await self.forward(scope, receive, send, h, user, upload)
        finally:
            if upload:
                self.uploading = False

    async def forward(self, scope, receive, send, h, user, upload):
        # Only the headers required by the core cross the boundary.
        headers = [(b'host', b'127.0.0.1'),
                   (b'authorization', b'Bearer '+self.core.tokens[user].encode())]
        for name in ('content-type','x-raster-name','x-raster-extension'):
            if name in h:
                headers.append((name.encode(), h[name].encode('latin1')))
        if scope['method'] == 'POST':
            size = h.get('content-length', '')
            if not re.fullmatch('[0-9]{1,9}', size):
                return reply(411, 'LENGTH_REQUIRED')
            if int(size) > (CHUNK if upload else 16384):
                return reply(413, 'REQUEST_TOO_LARGE')
            data = bytearray()
            async with asyncio.timeout(60):
                async for block in Request(scope, receive).stream():
                    if len(data)+len(block) > int(size):
                        return reply(400, 'BAD_LENGTH')
                    data.extend(block)
            if len(data) != int(size):
                return reply(400, 'BAD_LENGTH')
            if upload:
                if h.get('content-type') != 'application/octet-stream':
                    return reply(415, 'BINARY_REQUIRED')
                if 'x-sq-part' in h:
                    data = self.assemble(user, h, data)
                    if isinstance(data, JSONResponse):
                        return data
            headers.append((b'content-length', str(len(data)).encode()))
            original = receive
            sent = False

            async def receive():
                nonlocal sent
                if sent:
                    return await original()
                sent = True
                return {'type':'http.request', 'body': bytes(data), 'more_body':False}

        await self.core.app({**scope, 'headers':headers}, receive, send)

    def expire(self, user, deadline):
        current = self.parts.get(user)
        if current and current[0] == deadline:
            del self.parts[user]

    def assemble(self, user, headers, data):
        part = re.fullmatch(r'([0-9a-f]{32}):([0-9]{1,8}):([0-9]{1,8})', headers['x-sq-part'])
        if not part:
            return reply(400, 'INVALID_PART')
        offset, total = int(part[2]), int(part[3])
        if not 0 <= offset < total <= MAX or len(data) != min(CHUNK, total-offset):
            return reply(413, 'INVALID_SIZE')
        key = (part[1], total, headers.get('x-raster-name'), headers.get('x-raster-extension'))
        now = time.monotonic()
        for owner in list(self.parts):
            if self.parts[owner][0] <= now:
                del self.parts[owner]
        if not offset:
            if user not in self.parts and len(self.parts) >= 2:
                return reply(429, 'UPLOAD_BUSY')
            deadline = now+180
            self.parts[user] = (deadline, key, bytearray())
            asyncio.get_running_loop().call_later(180, self.expire, user, deadline)
        current = self.parts.get(user)
        if not current or current[1] != key or len(current[2]) != offset:
            return reply(409, 'UPLOAD_ORDER')
        current[2].extend(data)
        if len(current[2]) != total:
            return reply(202, 'partial')
        return self.parts.pop(user)[2]


def configured():
    if (os.name != 'posix' or os.getuid() == 0 or os.getenv('SATQUERY_DEVICE') != 'cpu'
            or os.getenv('SATQUERY_STORAGE_REVIEWED') != 'durable-posix-v1'):
        raise ValueError('Require private CPU profile and verified persistent POSIX storage')
    os.umask(0o077)
    root = private(os.environ['SATQUERY_STORE'])
    users = json.loads(os.environ.pop('SATQUERY_OWNERS'))
    key = bytes.fromhex(os.environ.pop('SATQUERY_STATE_KEY'))
    gateway = Space(root, key, users, os.environ.pop('SATQUERY_BRIDGE'))
    for user in gateway.core.tokens:
        for name in ('state-format.json', 'state.sqlite3'):
            if not safe_path(root/user/'.control'/name).is_file():
                raise ValueError('Provisioning required before launch')
    gateway.core.check()
    return gateway
