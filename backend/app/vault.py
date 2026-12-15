"""Encrypted snapshots of a quiescent local SQLite/asset replica, never a mounted DB."""
import hashlib
import hmac
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from .pipeline.files import canonical, inside, safe_path
from .recovery import inventory

BLOCK = 8 * 1024**2
MAX_INDEX = 8 * 1024**2


class SnapshotStore:
    """A private immutable object namespace and a compare-and-swap index."""

    def __init__(self, remote, key, root):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        if len(key) != 32:
            raise ValueError('Require a distinct random 256-bit snapshot key')
        self.root = safe_path(root)
        self.remote = remote
        self.context = canonical(['satquery-snapshot-v1', remote.namespace, str(self.root)])
        self.names = hmac.digest(key, b'names'+self.context, 'sha256')
        self.cipher = AESGCM(hmac.digest(key, b'content'+self.context, 'sha256'))
        self.revision = None
        self.mapping = {}

    def seal(self, name, data):
        nonce = os.urandom(12)
        return nonce + self.cipher.encrypt(nonce, data, self.context+name.encode())

    def open(self, name, encrypted):
        return self.cipher.decrypt(encrypted[:12], encrypted[12:], self.context+name.encode())

    def load(self, *, bootstrap=False):
        revision, data = self.remote.head()
        if bootstrap:
            if data is not None or not self.root.is_dir():
                raise ValueError('First snapshot requires an empty index and provisioned replica')
            # The server lease creates this directory on first startup. Include
            # the directory, never volatile lock handles, in the initial snapshot.
            inside(self.root, self.root/'.control').mkdir(mode=0o700, exist_ok=True)
            self.revision = revision
            self.save()
            return
        if data is None or len(data) > MAX_INDEX:
            raise ValueError('Missing or oversized index')
        manifest = json.loads(self.open('index', data))
        entries = manifest['entries']
        if self.root.exists():
            if inventory(self.root) != entries:
                raise ValueError('Divergent replica. Preserve it for offline reconciliation.')
        else:
            self.restore(entries, manifest['mapping'])
        if self.remote.head()[0] != revision:
            raise ValueError('Index changed during recovery')
        self.revision, self.mapping = revision, manifest['mapping']

    def verify_remote(self):
        """Prove all referenced blocks are retrievable, even with a warm replica."""
        revision, data = self.remote.head()
        if revision != self.revision or not data or len(data) > MAX_INDEX:
            raise ValueError('Unconfirmed snapshot revision')
        manifest = json.loads(self.open('index', data))
        entries = manifest['entries']
        if inventory(self.root) != entries or self.mapping != manifest['mapping']:
            raise ValueError('Replica does not match index')
        for sha, size in {tuple(meta) for meta in entries.values() if meta is not None}:
            check = hashlib.sha256()
            for name in self.mapping[sha]:
                block = self.open(name, self.remote.read(name))
                size -= len(block)
                if len(block) > BLOCK or size < 0:
                    raise ValueError('Oversized recovery block')
                check.update(block)
            if size or check.hexdigest() != sha:
                raise ValueError('Recovery digest mismatch')
        if self.remote.head() != (revision, data):
            raise ValueError('Index changed during verification')

    def restore(self, entries, mapping):
        with TemporaryDirectory(dir=self.root.parent) as work:
            stage = Path(work)/'store'
            stage.mkdir(mode=0o700)
            for rel, meta in sorted(entries.items()):
                target = inside(stage, stage/rel)
                if meta is None:
                    target.mkdir(mode=0o700)
                    continue
                with target.open('xb') as stream:
                    for name in mapping[meta[0]]:
                        block = self.open(name, self.remote.read(name))
                        if len(block) > BLOCK or stream.tell()+len(block) > meta[1]:
                            raise ValueError('Oversized object')
                        stream.write(block)
                target.chmod(0o400 if 'models' in target.relative_to(stage).parts else 0o600)
            if inventory(stage) != entries or self.root.exists():
                raise ValueError('Restore failed integrity or destination checks')
            stage.rename(self.root)

    def save(self):
        if self.revision is None or self.remote.head()[0] != self.revision:
            raise ValueError('Stale or absent snapshot revision')
        entries = inventory(self.root)
        mapping = {}
        for rel, meta in entries.items():
            if meta is None or meta[0] in mapping:
                continue
            sha, _ = meta
            if sha in self.mapping:
                mapping[sha] = self.mapping[sha]
                continue
            names = []
            check = hashlib.sha256()
            with inside(self.root, self.root/rel).open('rb') as stream:
                while block := stream.read(BLOCK):
                    check.update(block)
                    name = hmac.new(self.names, block, 'sha256').hexdigest()
                    if not self.remote.exists(name):
                        self.remote.put(name, self.seal(name, block))
                    if self.open(name, self.remote.read(name)) != block:
                        raise ValueError('Remote verification failed')
                    names.append(name)
            if check.hexdigest() != sha:
                raise ValueError('Concurrent replica change')
            mapping[sha] = names
        index = self.seal('index', canonical({'entries':entries, 'mapping':mapping}))
        if len(index) > MAX_INDEX or inventory(self.root) != entries:
            raise ValueError('Oversized index or unstable snapshot')
        version = self.remote.publish(self.revision, index)
        if self.remote.head() != (version, index):
            raise ValueError('Unconfirmed index commit')
        self.revision, self.mapping = version, mapping
