"""Operator-only, authenticated SQLite snapshots. Never replace a live store."""
from contextlib import closing
import hmac
import os
import sqlite3

from .files import PipelineError, digest, read_json, safe_path, write_json


def _outside(state, directory):
    directory = safe_path(directory)
    if directory.resolve().is_relative_to(state.root.resolve()):
        raise PipelineError('UNSAFE_PATH', 'Use a separate, private backup directory.')
    return directory


def _verify(state, path):
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        if (db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]
                or db.execute('PRAGMA user_version').fetchone() != (1,)
                or state.get(db, 'configuration') != state.configuration()):
            raise PipelineError('STATE_INTEGRITY', 'Invalid snapshot or incompatible configuration.')
        for name, in db.execute('SELECT name FROM records'):
            state.get(db, name)
        state.validate_catalog(db)


def _receipt(state, path):
    sha, size = digest(path, state.policy.aggregate_bytes)
    return dict(format='satquery-state-v1', store=state.store_id, sha256=sha, size=size)


def _key(state):
    return hmac.digest(state.storage.key, state.domain + b'backup-v1', 'sha256')


def snapshot(state, directory):
    """Online consistent copy. Only a completed signed snapshot can be restored."""
    directory = _outside(state, directory)
    directory.mkdir(mode=0o700)
    path = directory / 'state.sqlite3'
    with state.transaction(read_only=True) as source, closing(sqlite3.connect(path)) as target:
        source.backup(target)
    _verify(state, path)
    receipt = _receipt(state, path)
    write_json(directory / 'snapshot.json', receipt, 4096, _key(state))
    return receipt


def restore_copy(state, directory, destination):
    """Restore for offline inspection in a fresh private directory. No automatic cutover."""
    directory = _outside(state, directory)
    destination = _outside(state, destination)
    receipt = read_json(directory / 'snapshot.json', 4096, _key(state))
    source = safe_path(directory / 'state.sqlite3')
    if receipt != _receipt(state, source):
        raise PipelineError('STATE_INTEGRITY', 'Snapshot authentication failed.')
    destination.mkdir(mode=0o700)
    path = destination / 'state.sqlite3'
    with source.open('rb') as src, path.open('xb') as dst:
        remaining = receipt['size']
        while remaining:
            block = src.read(min(1024**2, remaining))
            if not block:
                raise PipelineError('STATE_INTEGRITY', 'Incomplete snapshot.')
            dst.write(block)
            remaining -= len(block)
        dst.flush()
        os.fsync(dst.fileno())
    if receipt != _receipt(state, path):
        raise PipelineError('STATE_INTEGRITY', 'Restore verification failed.')
    _verify(state, path)
    return path
