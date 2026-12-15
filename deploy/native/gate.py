"""Independent native runtime gate. Does not grant clearance for the Space SDK."""
from concurrent.futures import ThreadPoolExecutor
from importlib import metadata, util
from pathlib import Path
import re
import subprocess
import sys

from deploy.space.check_release import audit

LOCK = Path(__file__).with_name('requirements.txt')


def normalize(package):
    return re.sub('[-_.]+', '-', package).lower()


def installed():
    if sys.version_info[:3] != (3, 12, 12) or sys.platform != 'linux':
        raise RuntimeError('Require the qualified Linux CPython 3.12.12 runtime')
    entries = LOCK.read_text(encoding='utf8').splitlines()
    expected = {}
    for line in entries:
        if not re.search(r' --hash=sha256:[0-9a-f]{64}$', line):
            raise RuntimeError('Unhashed dependency')
        if line.startswith('torch @ '):
            name, version = 'torch', '2.13.0+cpu'
            if f'torch-{version.replace("+", "%2B")}-cp312-' not in line:
                raise RuntimeError('Wrong CPU wheel')
        else:
            name, version = line.split()[0].split('==')
        expected[normalize(name)] = version
    actual = [(normalize(d.name), d.version) for d in metadata.distributions()]
    if (not {'fastapi', 'cryptography', 'huggingface-hub', 'torch', 'uvicorn'} <= expected.keys()
            or len(expected) != len(entries) or sorted(actual) != sorted(expected.items())
            or any(util.find_spec(m) is not None for m in ('orjson','gradio','meteorjson'))):
        raise RuntimeError('Unqualified environment or unexpected serializer')
    subprocess.run([sys.executable, '-m', 'pip', 'check'], check=True)
    return entries


def verify(pins):
    with ThreadPoolExecutor(max_workers=4) as workers:
        records = dict(workers.map(audit, pins))
    issues = {name: value for name, value in records.items() if value}
    print(len(records), 'native versions checked', issues)
    if issues or len(records) != len(pins):
        raise SystemExit('BLOCKED: native dependency gate')


if __name__ == '__main__':
    verify(installed())
