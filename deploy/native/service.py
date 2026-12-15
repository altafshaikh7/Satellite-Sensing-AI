"""Single-replica CPU candidate. No Gradio runtime or ZeroGPU allocation."""
import argparse
import asyncio
import os
from pathlib import Path
import secrets

from starlette.concurrency import run_in_threadpool

from backend.app.deployment import private
from backend.app.hub_store import HubStore
from backend.app.pipeline.files import safe_path
from backend.app.pipeline.locks import FileLock
from backend.app.space import RUN, Space, configured, reply
from backend.app.vault import SnapshotStore
from .gate import installed, verify


class DurableSpace(Space):
    """Commit successful mutations before replying. Jobs publish before terminal polling."""
    def __init__(self, snapshots, key, users, bridge):
        super().__init__(snapshots.root, key, users, bridge)
        self.snapshots = snapshots
        self.serial = asyncio.Lock()
        self.fenced = False

    async def checkpoint(self):
        try:
            await run_in_threadpool(self.snapshots.save)
        except BaseException:
            self.fenced = True
            raise

    async def execute(self, service, pair):
        try:
            await run_in_threadpool(service.run, pair[1])
        except Exception:
            self.failed[pair[0]] = pair[1]
        finally:
            async with self.serial:
                try:
                    await self.checkpoint()
                except Exception:
                    self.failed[pair[0]] = pair[1]
                finally:
                    self.running = None

    @staticmethod
    def mutates(scope):
        # The preview GET executes a real raster job and records its output.
        return scope['method'] in ('POST', 'DELETE') or scope['path'].endswith('/preview')

    async def forward(self, scope, receive, send, h, user, upload):
        # Space.dispatch has already checked credentials and rate limits.
        if self.running and self.mutates(scope) and not scope['path'].endswith('/cancel'):
            return reply(429, 'WORKER_BUSY')
        return await super().forward(scope, receive, send, h, user, upload)

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await super().__call__(scope, receive, send)
        async with self.serial:
            if self.fenced:
                return await reply(503, 'RECOVERY_REQUIRED')(scope, receive, send)
            path = scope['path']
            if not self.mutates(scope) or RUN.fullmatch(path):
                return await super().__call__(scope, receive, send)
            messages = []

            async def hold(message):
                messages.append(message)

            try:
                await super().__call__(scope, receive, hold)
                status = messages[0]['status']
                if status in (200, 201, 204):
                    if self.running:
                        # Cancellation is a request. The terminal job checkpoint
                        # persists the final lifecycle before it can be polled.
                        return await reply(202, 'cancellation_requested')(scope, receive, send)
                    await self.checkpoint()
            except Exception:
                self.fenced = True
                return await reply(503, 'RECOVERY_REQUIRED')(scope, receive, send)
            for message in messages:
                await send(message)


def bucket_service(seed=False, scrub=False):
    import json
    from huggingface_hub import HfApi
    if os.environ.get('SATQUERY_STORAGE_REVIEWED') != 'private-bucket-v1':
        raise ValueError('Explicit private bucket review required')
    root = safe_path(Path(os.environ['SATQUERY_STORE']))
    private(root.parent)
    if root.exists():
        private(root)
    key = bytes.fromhex(os.environ.pop('SATQUERY_STATE_KEY'))
    vault_key = bytes.fromhex(os.environ.pop('SATQUERY_SNAPSHOT_KEY'))
    if len(key) != 32 or secrets.compare_digest(key, vault_key):
        raise ValueError('State and backup keys must differ')
    token = os.environ.pop('SATQUERY_STORAGE_TOKEN')
    if not token or os.getenv('HF_ENDPOINT') or os.getenv('HF_HUB_OFFLINE') == '1':
        raise ValueError('Explicit private Hub storage configuration required')
    api = HfApi(token=token, endpoint='https://huggingface.co')
    transport = HubStore(api, os.environ['SATQUERY_BUCKET'], os.environ['SATQUERY_INDEX_REPO'],
                         int(os.environ['SATQUERY_BUCKET_BYTES']))
    snapshots = SnapshotStore(transport, vault_key, root)
    if seed and not root.is_dir():
        raise ValueError('A provisioned replica is required')
    if not seed:
        snapshots.load()
    users = json.loads(os.environ.pop('SATQUERY_OWNERS'))
    gateway = DurableSpace(snapshots, key, users, os.environ.pop('SATQUERY_BRIDGE'))
    with FileLock(root, 'application').held():
        if {entry.name for entry in root.iterdir()} - {'.control'} != set(gateway.core.tokens):
            raise ValueError('Unexpected tenant or unrelated content in store')
        for name in gateway.core.tokens:
            for file in ('state.sqlite3', 'state-format.json'):
                if not safe_path(root/name/'.control'/file).is_file():
                    raise ValueError('Incomplete tenant replica')
        gateway.core.check()
        if seed:
            snapshots.load(bootstrap=True)
        elif scrub:
            snapshots.verify_remote()
    return gateway


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['check','serve','seed'])
    args = parser.parse_args()
    pins = installed()
    if os.getuid() == 0 or os.environ.get('SATQUERY_DEVICE') != 'cpu':
        raise ValueError('Unprivileged CPU runtime required')
    os.umask(0o077)
    if args.action in ('seed', 'serve'):
        verify(pins)
    if args.action == 'seed':
        if os.environ.get('SATQUERY_SEED_APPROVED') != 'initial-private-backup':
            raise ValueError('Initial cloud snapshot needs separate approval')
        return bucket_service(seed=True)
    if os.environ.get('SATQUERY_STORAGE_REVIEWED') == 'private-bucket-v1':
        service = bucket_service(scrub=args.action == 'check')
    else:
        service = configured()
    if args.action == 'serve':
        import uvicorn
        uvicorn.run(service, host='127.0.0.1', port=7860, ws='none', proxy_headers=False,
                    access_log=False, server_header=False, limit_concurrency=32,
                    interface='asgi3', lifespan='on', log_level='warning')


if __name__ == '__main__':
    main()
