"""Isolated loopback API for one approved laptop operator. Never starts a tunnel."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys

SOURCE = Path(__file__).resolve().parents[2]


# Match the existing single-worker Windows launcher. The default API budget
# is smaller than the signed minimum for the four vision-language models.
BUDGETS = {'memory_bytes': 3 * 1024**3, 'timeout_seconds': 300,
           'max_input_bytes': 32 * 1024**2, 'concurrency': 1}


def operator_config(root):
    """Reject a credential or database borrowed from a different tenant."""
    from backend.app.pipeline.files import safe_path
    private = safe_path(root / 'secrets')
    config = safe_path(private / 'local.json')
    token = safe_path(private / 'access-token.txt').read_text('ascii').strip()
    expected = {
        'budgets': BUDGETS,
        'storage_root': str(safe_path(root / 'users')),
        'key_file': str(safe_path(private / 'manifest.key')),
        'token_sha256_users': {hashlib.sha256(token.encode()).hexdigest(): 'operator'},
    }
    if len(token) < 32 or json.loads(config.read_bytes()) != expected:
        raise ValueError('Unexpected laptop tenant or credentials')
    return config


def provision(runtime):
    """Copy only approved model packages from the signed qualification registry."""
    from backend.app.api import configured_app
    from backend.app.ai.importer import import_model
    from backend.app.deployment import inventory
    from backend.app.pipeline.files import safe_path

    destination = safe_path(runtime / 'session')
    if destination.exists():
        raise ValueError('Session store already exists. Refusing to overwrite.')
    os.environ['SATQUERY_CONFIG'] = str(safe_path(runtime / 'secrets' / 'local.json'))
    source = configured_app().state.service_for('operator')
    if source.storage.root.resolve() != runtime / 'users' / 'operator' or not inventory(source):
        raise ValueError('Missing approved qualification inventory')
    with source.storage.state.transaction(read_only=True) as db:
        cards = [record['metadata'] for _, record in source.storage.state.records(db, 'model:')]

    private = destination / 'secrets'
    private.mkdir(parents=True)
    token = secrets.token_urlsafe(40)
    with (private / 'access-token.txt').open('x', encoding='ascii') as stream:
        stream.write(token)
    with (private / 'manifest.key').open('xb') as stream:
        stream.write(secrets.token_bytes(32))
    with (private / 'local.json').open('x', encoding='utf-8') as stream:
        json.dump({'budgets': BUDGETS, 'storage_root': str(destination / 'users'),
                   'key_file': str(private / 'manifest.key'),
                   'token_sha256_users': {hashlib.sha256(token.encode()).hexdigest(): 'operator'}}, stream)
    os.environ['SATQUERY_CONFIG'] = str(operator_config(destination))
    target = configured_app().state.service_for('operator')
    for card in cards:
        identity = card['model_id'], card['version']
        record = source.registry.record(*identity)
        import_model(target.storage, source.registry.directory(*identity),
                     record['metadata'], record['approval'])
    if not inventory(target):
        raise ValueError('Session inventory failed')
    print('Separate operator store ready. No existing analyses or images imported.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['prepare', 'serve'])
    parser.add_argument('--device', choices=['cpu', 'cuda'], default='cuda')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    runtime = Path(sys.prefix).parent
    if (not sys.flags.isolated or not __debug__ or runtime.name != 'laptop-qualification-1215'
            or runtime.parent.name != '.cache' or Path(sys.prefix).name != 'cuda'):
        raise SystemExit('Require the isolated laptop Python with -I and no optimization.')
    sys.path.insert(0, str(SOURCE))
    from deploy.laptop.check import main as check
    check(runtime.parents[1], isolated=True)
    os.environ.update(SATQUERY_DEVICE=args.device, SATQUERY_CD_TILING='1',
                      SATQUERY_FUSION_ROOT=str(runtime.parent / 'sq126'),
                      PROJ_NETWORK='OFF', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    if args.action == 'prepare':
        provision(runtime)
        return
    import uvicorn
    from backend.app.api import configured_app
    from backend.app.deployment import inventory
    if args.device == 'cuda':
        import torch
        if not torch.cuda.is_available():
            raise SystemExit('CUDA unavailable. Explicitly select CPU or repair CUDA.')
    os.environ['SATQUERY_CONFIG'] = str(operator_config(runtime / 'session'))
    app = configured_app()
    if not inventory(app.state.service_for('operator')):
        raise SystemExit('Five approved models required')
    uvicorn.run(app, host='127.0.0.1', port=args.port, proxy_headers=False,
                access_log=False, ws='none')


if __name__ == '__main__':
    main()
