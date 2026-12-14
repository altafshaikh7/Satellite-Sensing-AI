"""Local kernel-released locks, never PID/elapsed-time stale-lock guesses."""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import time
from .files import safe_path, PipelineError


class FileLock:
    def __init__(self, root, name):
        if not re.fullmatch(r'(owner|worker|stage|plan|analysis|model|delete)-[0-9a-f]{32}|slot-[0-9]{1,2}|initialize|sqlite-writer|application', name):
            raise PipelineError('UNSAFE_ID', 'Invalid internal lock name.')
        self.path = safe_path(Path(root)/'.control'/'locks'/f'{name}.lock')
        self.handle = None

    def acquire(self, timeout=0):
        deadline = time.monotonic()+timeout
        self.path.parent.mkdir(parents=True, exist_ok=True)
        while True:
            handle = self.path.open('a+b')
            try:
                if os.name == 'nt':
                    import msvcrt
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.handle = handle
                return True
            except OSError:
                handle.close()
                if time.monotonic() >= deadline:
                    return False
                time.sleep(min(0.02, max(0,deadline-time.monotonic())))

    def release(self):
        if self.handle is not None:
            try:
                if os.name == 'nt':
                    import msvcrt
                    self.handle.seek(0)
                    msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
            finally:
                self.handle.close()
                self.handle = None

    @contextmanager
    def held(self, timeout=0):
        if not self.acquire(timeout):
            raise PipelineError('BUSY', 'Operation is owned by another process; no stale takeover.')
        try:
            yield self
        finally:
            self.release()


@contextmanager
def worker_slot(root, count, deadline):
    while True:
        for index in range(count):
            lock = FileLock(root, f'slot-{index}')
            if lock.acquire():
                try:
                    yield index
                finally:
                    lock.release()
                return
        if time.monotonic() >= deadline:
            raise PipelineError('TIMEOUT', 'Cross-process worker admission deadline exceeded.')
        time.sleep(0.02)
