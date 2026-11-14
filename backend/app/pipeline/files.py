"""Bounded IO and conservative local-path checks for application-owned roots."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import shutil
import stat
import time
import uuid


class PipelineError(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def safe_path(path):
    path = Path(path)
    if not path.is_absolute() or '..' in path.parts or str(path).startswith(('\\\\', '//')):
        raise PipelineError('UNSAFE_PATH', 'An absolute local path without traversal is required.')
    if any(':' in p for p in path.parts[1:]):
        raise PipelineError('UNSAFE_PATH', 'Alternate streams are not accepted.')
    for item in [*reversed(path.parents), path]:
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise PipelineError('UNSAFE_PATH', 'Symlinks, junctions and reparse points are rejected.')
    return path


def inside(root, path):
    safe_path(root)
    safe_path(path)
    if not path.resolve().is_relative_to(root.resolve()) or path.resolve() == root.resolve():
        raise PipelineError('UNSAFE_PATH', 'Path escapes controlled storage.')
    return path


def digest(path, limit, deadline=None):
    safe_path(path)
    sha = hashlib.sha256()
    size = 0
    with Path(path).open('rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise PipelineError('UNSAFE_PATH', 'Regular files only.')
        while chunk := stream.read(1024*1024):
            if deadline is not None and time.monotonic() > deadline:
                raise PipelineError('TIMEOUT', 'Integrity verification deadline exceeded.')
            size += len(chunk)
            if size > limit:
                raise PipelineError('SIZE_LIMIT', 'File exceeds byte budget.')
            sha.update(chunk)
    return sha.hexdigest(), size


def canonical(value):
    if hasattr(value, 'model_dump'):
        value = value.model_dump(mode='json', exclude_computed_fields=True)
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def load_signing_key(path):
    """Read an existing application-owned 32-byte secret; never create a fallback.

    Caller must provision Windows ACLs. Path checks do not prove exclusive access.
    Keep this file outside input storage and Git; never pass its value to a worker.
    """
    path = safe_path(Path(path))
    try:
        with path.open('rb') as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise PipelineError('KEY_CONFIGURATION', 'Signing key must be a regular file.')
            value = stream.read(33)
    except OSError as exc:
        raise PipelineError('KEY_CONFIGURATION', 'Signing key file is unavailable; no fallback is permitted.') from exc
    if len(value) != 32:
        raise PipelineError('KEY_CONFIGURATION', 'Signing key file must contain exactly 32 raw random bytes.')
    return value


def write_json(path, value, limit, key=None):
    body = canonical(value)
    if key:
        body = canonical({'payload': json.loads(body), 'hmac_sha256': hmac.new(key, body, 'sha256').hexdigest()})
    if len(body) > limit:
        raise PipelineError('MANIFEST_LIMIT', 'Manifest exceeds budget.')
    temporary = path.with_name('.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('xb') as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def read_json(path, limit, key=None):
    safe_path(path)
    with path.open('rb') as stream:
        raw = stream.read(limit+1)
    if len(raw) > limit:
        raise PipelineError('MANIFEST_LIMIT', 'Manifest exceeds budget.')
    try:
        value = json.loads(raw)
        if key is not None:
            if not isinstance(value, dict) or set(value) != {'payload', 'hmac_sha256'}:
                raise ValueError('Invalid signed envelope.')
            supplied = value['hmac_sha256']
            if not isinstance(supplied, str) or len(supplied) != 64 or any(c not in '0123456789abcdef' for c in supplied):
                raise ValueError('Invalid signature encoding.')
            signature = hmac.new(key, canonical(value['payload']), 'sha256').hexdigest()
            if not hmac.compare_digest(signature, supplied):
                raise ValueError('Signature mismatch.')
            value = value['payload']
        return value
    except (ValueError, TypeError, KeyError) as exc:
        raise PipelineError('MANIFEST_INTEGRITY' if key is not None else 'WORKER_PROTOCOL',
                            'Manifest authentication or JSON validation failed.') from exc


def remove_owned(root, directory):
    """Only a known child of the controlled root; never follow redirection."""
    inside(root, directory)
    if not directory.exists():
        return
    for base, dirs, files in os.walk(directory, followlinks=False):
        for name in dirs + files:
            path=safe_path(Path(base)/name)
            if path.is_file() and path.stat().st_nlink>1:
                raise PipelineError('UNSAFE_PATH','Cleanup refuses hard-linked files.')
    for base, _, files in os.walk(directory):
        for name in files:
            (Path(base)/name).chmod(stat.S_IWRITE | stat.S_IREAD)
    shutil.rmtree(directory)
