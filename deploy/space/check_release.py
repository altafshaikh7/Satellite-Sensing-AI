"""Read-only, fail-closed package gate and optional approved private Space probe."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import urllib.request


def audit(line):
    match = re.fullmatch(r'([a-zA-Z0-9_.-]+)==([a-zA-Z0-9_.-]+) --hash=sha256:([0-9a-f]{64})', line)
    if match:
        name, version, digest = match.groups()
    else:
        torch = re.fullmatch(r'torch @ https://download-r2\.pytorch\.org/whl/cpu/torch-([0-9.]+)'
                             r'%2Bcpu-cp312-cp312-manylinux_2_28_x86_64\.whl --hash=sha256:[a-f0-9]{64}', line)
        if not torch:
            raise ValueError('Unexpected wheel origin or missing hash')
        name, version, digest = 'torch', torch[1], None
    with urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{version}/json', timeout=30) as stream:
        record = json.load(stream)
    if digest and not any(f['digests']['sha256'] == digest and not f['yanked'] for f in record['urls']):
        raise ValueError('Unlisted or withdrawn wheel for '+name)
    return name, [v['id'] for v in record['vulnerabilities'] if not v['withdrawn']]


def probe():
    import httpx
    target = os.environ['SATQUERY_SPACE']
    if not re.fullmatch(r'https://[a-z0-9-]+\.hf\.space', target):
        raise ValueError('Expected the private Space direct HTTPS origin')
    auth = {'X-HF-Authorization': 'Bearer '+os.environ['SATQUERY_HF_TOKEN'],
            'X-SQ-Bridge': os.environ['SATQUERY_BRIDGE'],
            'X-SQ-Owner': sha256(os.environ['SATQUERY_CLIENT_TOKEN'].encode()).hexdigest()}
    with httpx.Client(base_url=target, trust_env=False, timeout=105, follow_redirects=False) as client:
        if client.get('/readyz', headers={'X-HF-Authorization':auth['X-HF-Authorization']}).status_code != 403:
            raise SystemExit('Unverified relay boundary')
        for route in ['/healthz','/readyz','/api/capabilities']:
            result = client.get(route, headers=auth)
            if result.status_code != 200:
                raise SystemExit(f'{route} returned {result.status_code}')
            if route == '/api/capabilities':
                models = result.json()
                if len(models) != 5 or not all(m['available'] for m in models):
                    raise SystemExit('Five models required')
    print('Authenticated inventory available. Inference and persistence still require separate tests.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--probe-approved-space', action='store_true')
    args = parser.parse_args()
    entries = [line for line in Path(__file__).with_name('requirements.txt').read_text().splitlines()
               if line and not line.startswith('#')]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(pool.map(audit, entries))
    issues = {k:v for k,v in results.items() if v}
    print(len(results), 'dependency versions checked', issues)
    if not {'torch','gradio','fastapi','orjson'} <= results.keys() or len(entries) != len(results) or issues:
        raise SystemExit('BLOCKED: dependency gate')
    if args.probe_approved_space:
        probe()
