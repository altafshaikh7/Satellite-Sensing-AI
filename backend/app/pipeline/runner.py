"""One fixed Python worker entry point; monitored limits, no arbitrary commands."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

from .files import PipelineError, safe_path, write_json, read_json


def resident_bytes(process):
    if os.name == 'nt':
        class Counters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize',
                'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
                'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        api = ctypes.WinDLL('psapi', use_last_error=True).GetProcessMemoryInfo
        api.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        api.restype = wintypes.BOOL
        if not api(wintypes.HANDLE(int(process._handle)), ctypes.byref(counters), counters.cb):
            raise PipelineError('MONITOR_FAILED', 'Cannot measure worker memory.')
        # Commit as well as RSS: avoid a false low reading after paging.
        return max(counters.WorkingSetSize, counters.PagefileUsage)
    status = Path(f'/proc/{process.pid}/status').read_text()
    return max(int(line.split()[1])*1024 for line in status.splitlines()
               if line.startswith(('VmRSS:', 'VmSize:')))


def tree_bytes(directory):
    total = 0
    for base, dirs, files in os.walk(directory, followlinks=False):
        for name in dirs + files:
            path = safe_path(Path(base)/name)
            try:
                if path.is_file():
                    total += path.stat().st_size
            except FileNotFoundError:
                pass  # Atomic JSON finalization may remove a scanned temporary name.
    return total


class Runner:
    def __init__(self, budgets):
        self.budgets = budgets.model_copy(deep=True)
        self._slots = threading.BoundedSemaphore(budgets.concurrency)
        self._lock = threading.Lock()
        self.active = 0
        self.peak_active = 0
        self.coordination_root = None
        self.quota_check = None

    def run(self, request, directory, deadline=None):
        """Queue wait and spawn startup count against the deadline."""
        start = time.monotonic()
        deadline = min(deadline or float('inf'), start + self.budgets.timeout_seconds)
        if not self._slots.acquire(timeout=max(0, deadline-start)):
            raise PipelineError('TIMEOUT', 'Worker queue deadline exceeded.')
        process = None
        from backend.app.ai.fusion_pool import engine,lock
        inference=(request.get('job') or {}).get('inference')
        locked=False
        served=False
        try:
            with self._lock:
                self.active += 1
                self.peak_active = max(self.peak_active, self.active)
            if inference:
                locked=lock.acquire(timeout=max(0,deadline-time.monotonic()))
                if not locked:
                    raise PipelineError('TIMEOUT','Inference slot unavailable.')
                if inference['model_id']!='satquery-fusion-v1':
                    engine.stop()
            request_file = directory/'request.json'
            if self.coordination_root is not None:
                # Generated IDs only. The child holds these kernel locks itself,
                # so parent death cannot release an active child's worker slot.
                identity=directory.parent.name if directory.name=='work' else directory.name
                request={**request,'coordination':{'root':str(self.coordination_root),'identity':identity,
                    'slots':self.budgets.concurrency,'deadline':deadline}}
            write_json(request_file, request, self.budgets.max_manifest_bytes)
            env = os.environ.copy()
            env.update(GDAL_NUM_THREADS='1', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
                       PROJ_NETWORK='OFF', PYTHONDONTWRITEBYTECODE='1')
            # Imports are from the application checkout, never the input directory.
            root = Path(__file__).resolve().parents[3]
            process = subprocess.Popen([sys.executable, '-m', 'backend.app.pipeline.worker', str(request_file)],
                cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, shell=False, close_fds=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            def check():
                if served and not (directory/'fusion-out.json').exists() and process.poll() is not None:
                    raise PipelineError('WORKER_EXIT','Raster worker exited during Fusion.')
                if getattr(self,'cancel_check',None) and self.cancel_check(identity):
                    raise PipelineError('CANCELLED','Worker cancellation requested; terminating and cleaning attempt.')
                if time.monotonic() > deadline:
                    raise PipelineError('TIMEOUT', 'Worker execution deadline exceeded.')
                if tree_bytes(directory) > self.budgets.max_output_bytes:
                    raise PipelineError('OUTPUT_LIMIT', 'Worker workspace exceeds disk budget.')
                if self.quota_check is not None:
                    self.quota_check()
                try:
                    memory = resident_bytes(process)
                except (OSError, PipelineError):
                    if process.poll() is None:
                        raise
                else:
                    if memory > self.budgets.memory_bytes:
                        raise PipelineError('MEMORY_LIMIT', 'Measured worker memory exceeds budget.')
            while process.poll() is None:
                check()
                if inference and inference['model_id']=='satquery-fusion-v1' and not served and (directory/'fusion-in.json').is_file():
                    served=True
                    engine.serve(directory,check,self.budgets.memory_bytes)
                time.sleep(self.budgets.poll_seconds)
            if time.monotonic() > deadline:
                raise PipelineError('TIMEOUT', 'Worker completed after deadline.')
            if tree_bytes(directory) > self.budgets.max_output_bytes:
                raise PipelineError('OUTPUT_LIMIT', 'Worker workspace exceeds disk budget.')
            if self.quota_check is not None:
                self.quota_check()
            if process.returncode != 0:
                raise PipelineError('WORKER_EXIT', f'Worker exited with code {process.returncode}.')
            result = read_json(directory/'result.json', self.budgets.max_manifest_bytes)
            if not result['success']:
                raise PipelineError(result['error']['code'], result['error']['message'])
            return result['result']
        finally:
            try:
                if process is not None:
                    if process.poll() is None:
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait(timeout=5)
                    process.wait()
            finally:
                with self._lock:
                    self.active -= 1
                if locked:lock.release()
                self._slots.release()
