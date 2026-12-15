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


def main(root):
    gpu = Path(root) / '.cache/gpu-env/Scripts/python.exe'
    fusion = Path(root).parent / 'SatQuery-ModelVault/Fusion-V1/.venv-fusion/Scripts/python.exe'
    packages = {}
    for profile, executable in [('CUDA', gpu), ('Fusion', fusion)]:
        for name, version in inspect_environment(executable):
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
        main(sys.argv[1])
    except Exception as error:
        raise SystemExit('BLOCKED: incomplete dependency verification (' + type(error).__name__ + ')') from None
