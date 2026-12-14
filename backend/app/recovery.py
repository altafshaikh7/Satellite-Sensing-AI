"""Offline store backup and same-path recovery. Run under the private service UID."""
import argparse
import hashlib
import hmac
import os
from pathlib import Path
import shutil
import sqlite3
import stat
from tempfile import TemporaryDirectory

from .pipeline.files import digest, safe_path, load_signing_key, read_json, write_json
from .pipeline.locks import FileLock

LIMIT = 32 * 1024**2


def inventory(root, destination=None):
    entries = {}
    databases = 0
    for folder, dirs, files in os.walk(root, onerror=raise_error):
        parent = safe_path(Path(folder))
        if parent.name == '.control' and 'locks' in dirs:
            dirs.remove('locks')
        for name in dirs + files:
            path = safe_path(parent/name)
            rel = path.relative_to(root)
            info = path.stat()
            target = destination/rel if destination else None
            if stat.S_ISDIR(info.st_mode):
                if target:
                    target.mkdir(mode=0o700)
                entries[rel.as_posix()] = None
                continue
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or name.endswith(('-wal', '-shm', '-journal'))):
                raise ValueError('Unsafe or active store entry')
            if name == 'state.sqlite3' and parent.name == '.control':
                db = sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True)
                try:
                    if (db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]
                            or db.execute('PRAGMA user_version').fetchone() != (1,)
                            or not safe_path(parent/'state-format.json').is_file()):
                        raise ValueError('State needs operator recovery')
                finally:
                    db.close()
                databases += 1
            entries[rel.as_posix()] = list(digest(path, info.st_size))
            if target:
                shutil.copyfile(path, target)
                target.chmod(info.st_mode & 0o600)
    if not databases:
        raise ValueError('No versioned databases found')
    return entries


def raise_error(error):
    raise error


def transfer(root, snapshot, key, *, restore=False):
    root, snapshot = safe_path(root), safe_path(snapshot)
    if root.is_relative_to(snapshot) or snapshot.is_relative_to(root):
        raise ValueError('Separate backup volume required')
    mac = hmac.new(key, b'satquery-store-backup-v1', hashlib.sha256).digest()
    source, target = (snapshot, root) if restore else (root, snapshot)
    if not source.is_dir() or target.exists():
        raise ValueError('Require existing source and absent destination')
    with TemporaryDirectory(dir=target.parent) as work:
        stage = Path(work)/'data'
        stage.mkdir(mode=0o700)
        if restore:
            manifest = read_json(safe_path(snapshot/'manifest.json'), LIMIT, mac)
            if manifest.get('root') != str(root) or manifest.get('version') != 1:
                raise ValueError('Restore to original absolute path only')
            entries = manifest['entries']
            if inventory(safe_path(snapshot/'data'), stage) != entries or inventory(stage) != entries:
                raise ValueError('Backup content mismatch')
            if target.exists():
                raise ValueError('Destination became occupied')
            stage.rename(root)
        else:
            with FileLock(root, 'application').held():
                entries = inventory(root, stage)
                if entries != inventory(stage) or entries != inventory(root):
                    raise ValueError('Store changed during backup')
                write_json(Path(work)/'manifest.json', {
                    'version': 1, 'root': str(root), 'entries': entries
                }, LIMIT, mac)
                if target.exists():
                    raise ValueError('Destination became occupied')
                Path(work).rename(snapshot)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['backup', 'restore'])
    parser.add_argument('root', type=Path)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('key', type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    if args.key.is_relative_to(args.root) or args.key.is_relative_to(args.snapshot):
        parser.error('Keep the signing key separate')
    transfer(args.root, args.snapshot, load_signing_key(args.key), restore=args.action == 'restore')
