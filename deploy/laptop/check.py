"""Read-only Windows preflight. Query only public distribution names and versions."""
import concurrent.futures
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.request


def inspect_environment(executable):
    subprocess.run([executable, '-I', '-B', '-m', 'pip', 'check'], check=True)
    command = ('import importlib.metadata as m,json;'
               'print(json.dumps([(d.name,d.version) for d in m.distributions()]))')
    installed = json.loads(subprocess.check_output([executable, '-I', '-B', '-c', command]))
    if not {'torch', 'transformers', 'safetensors'} <= {name.lower() for name, _ in installed}:
        raise ValueError('Incomplete model environment')
    return installed


def advisories(pair):
    name, version = pair
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', name) or not re.fullmatch(r'[A-Za-z0-9_.-]+', version):
        raise ValueError('Unrecognized distribution')
    url = f'https://pypi.org/pypi/{name}/{version}/json'
    with urllib.request.urlopen(url, timeout=25) as response:
        data = json.load(response)
    if response.geturl() != url or data['info']['version'] != version:
        raise ValueError('Unverified package response')
    return [entry['id'] for entry in data['vulnerabilities'] if not entry['withdrawn']]


def pinned():
    lock = Path(__file__).with_name('windows-cu126.lock.txt')
    expected = {}
    for line in lock.read_text(encoding='ascii').splitlines():
        requirement, digest = line.split(' --hash=sha256:')
        if not re.fullmatch('[a-f0-9]{64}', digest):
            raise ValueError('Missing wheel hash')
        if requirement.startswith('torch @ '):
            if (requirement != 'torch @ https://download-r2.pytorch.org/whl/cu126/'
                    'torch-2.13.0%2Bcu126-cp312-cp312-win_amd64.whl'
                    or digest != '380081ea098bf2b9e727aa85205d94790d884d17c62df3bb00a4f6a1047010a2'):
                raise ValueError('Unapproved CUDA build')
            name, version = 'torch', '2.13.0+cu126'
        else:
            name, version = requirement.split('==')
        expected[re.sub('[-_.]+', '-', name.lower())] = version
    if len(expected) != 59:
        raise ValueError('Incomplete qualification lock')
    return expected


def main(root, isolated=False):
    gpu = Path(root) / '.cache/gpu-env/Scripts/python.exe'
    fusion = Path(root).parent / 'SatQuery-ModelVault/Fusion-V1/.venv-fusion/Scripts/python.exe'
    if isolated:
        candidate = Path(root) / '.cache/laptop-qualification-1215'
        gpu = candidate / 'cuda/Scripts/python.exe'
        fusion = candidate.parent / 'sq126/.venv-fusion/Scripts/python.exe'
    packages = {}
    for profile, executable in [('CUDA', gpu), ('Fusion', fusion)]:
        installed = inspect_environment(executable)
        if isolated:
            actual = sorted((re.sub('[-_.]+', '-', n.lower()), v) for n, v in installed)
            if actual != sorted(pinned().items()):
                raise ValueError('Unexpected packages or unqualified versions')
            subprocess.run([executable, '-I', '-B', '-c',
                            'import sys; sys.exit(sys.version_info[:3] != (3,12,14))'], check=True)
        for name, version in installed:
            # CPU/CUDA wheels use the upstream public release for advisory matching.
            packages.setdefault((name, version.split('+')[0]), []).append(profile)
    blocked = False
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for pair, findings in zip(packages, pool.map(advisories, packages)):
            if findings:
                blocked = True
                print('/'.join(packages[pair]), *pair, len(findings), 'active records', *findings[:3])
    print(len(packages), 'public package versions checked')
    if blocked:
        raise SystemExit('BLOCKED: resolve advisories and requalify both runtimes before tunnel use.')


if __name__ == '__main__':
    try:
        if sys.argv[2:] not in ([], ['--isolated']):
            raise ValueError('Invalid runtime selector')
        main(sys.argv[1], isolated=len(sys.argv) == 3)
    except Exception as error:
        raise SystemExit('BLOCKED: incomplete dependency verification (' + type(error).__name__ + ')') from None
