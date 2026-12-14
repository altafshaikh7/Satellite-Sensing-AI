"""Offline verification and opt-in import of a pre-reviewed, private, pinned bundle."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from .ai.fusion_release import verify
from .ai.importer import import_model
from .ai.registry import inspect_artifacts
from .deployment import INVENTORIES, PrivateGateway, private
from .pipeline.files import canonical, inside, read_json, safe_path
from .pipeline.locks import FileLock
from .schemas.models import ModelMetadata, RegistrationApproval


def review(directory, expected):
    directory = safe_path(directory)
    manifest = read_json(inside(directory, directory/'release.json'), 8 * 1024**2)
    if hashlib.sha256(canonical(manifest)).hexdigest() != expected:
        raise ValueError('Unapproved release metadata')
    if set(manifest) != set(INVENTORIES) or len(verify()) != 31:
        raise ValueError('Incomplete inventory')
    for name, record in manifest.items():
        card = ModelMetadata.model_validate(record['metadata'])
        approval = RegistrationApproval.model_validate(record['approval'])
        if (name != card.model_id or card.version != '1.0.0'
                or hashlib.sha256(canonical(record['metadata']['files'])).hexdigest() != INVENTORIES[name]
                or not all((approval.license_reviewed, approval.execution_approved,
                            approval.trained_export_verified, approval.adapter_runtime_verified))):
            raise ValueError('Wrong model or incomplete approval')
        source = inside(directory, directory/name)
        inspect_artifacts(card, source)
    return manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['verify','provision'])
    parser.add_argument('bundle', type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    inventory = review(args.bundle, os.environ['SATQUERY_RELEASE_DIGEST'])
    if args.action == 'verify':
        print('Verified five original model inventories and Fusion release')
        return
    if (os.getuid() == 0 or os.environ.get('SATQUERY_DEVICE') != 'cpu'
            or os.environ.get('SATQUERY_CLOUD_PERMISSION') != os.environ['SATQUERY_RELEASE_DIGEST']
            or os.environ.get('SATQUERY_STORAGE_REVIEWED') != 'durable-posix-v1'):
        raise ValueError('Require approval specific to this release and persistent volume')
    root = private(os.environ['SATQUERY_STORE'])
    gateway = PrivateGateway(root, bytes.fromhex(os.environ.pop('SATQUERY_STATE_KEY')),
                             json.loads(os.environ.pop('SATQUERY_OWNERS')), None)
    with FileLock(root, 'application').held():
        for user in gateway.tokens:
            service = gateway.app.state.service_for(user)
            for name, record in inventory.items():
                card = record['metadata']
                if service.registry.status(name, card['version'])['registered']:
                    current = service.registry.record(name, card['version'])
                    if any(current[k] != record[k] for k in ('metadata', 'approval')):
                        raise ValueError('Conflicting registration')
                else:
                    import_model(service.storage, args.bundle/name, card, record['approval'])
        gateway.check()
    print('Private store ready')


if __name__ == '__main__':
    main()
