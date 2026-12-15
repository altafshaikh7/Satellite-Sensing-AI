"""Fail closed on registry drift and tenant confusion, without live provider access."""
import hashlib
import json
import secrets

import pytest

from deploy.laptop import check, serve


def test_qualified_inventory():
    pins = check.pinned()
    assert len(pins) == 59
    assert pins['torch'] == '2.13.0+cu126'
    assert pins['filelock'] == '4.3.0'
    assert pins['pillow'] == '13.0.0'


@pytest.mark.parametrize('change', ['extra', 'missing', 'duplicate', 'old', 'wrong-build'])
def test_unqualified_fusion_never_reaches_network(tmp_path, monkeypatch, change):
    pins = list(check.pinned().items())
    altered = pins.copy()
    if change == 'extra':
        altered.append(('unexpected', '1'))
    if change == 'missing':
        altered.pop()
    if change == 'duplicate':
        altered.append(pins[0])
    if change == 'old':
        altered[0] = (pins[0][0], '0.1')
    if change == 'wrong-build':
        altered[altered.index(('torch', '2.13.0+cu126'))] = ('torch', '2.13.0+cpu')
    monkeypatch.setattr(check, 'inspect_environment', lambda p: altered if 'sq126' in p.parts else pins)
    monkeypatch.setattr(check.subprocess, 'run', lambda *a, **k: None)
    monkeypatch.setattr(check, 'advisories', lambda p: pytest.fail('inventory mismatch must stop first'))
    with pytest.raises(ValueError, match='Unexpected packages'):
        check.main(tmp_path, isolated=True)


def test_active_advisory_is_fatal(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'inspect_environment', lambda p: list(check.pinned().items()))
    monkeypatch.setattr(check.subprocess, 'run', lambda *a, **k: None)
    monkeypatch.setattr(check, 'advisories', lambda p: ['test-advisory'] if p == ('torch', '2.13.0') else [])
    with pytest.raises(SystemExit, match='BLOCKED'):
        check.main(tmp_path, isolated=True)


def test_isolated_tenant_cannot_point_to_another_store(tmp_path):
    private = tmp_path / 'secrets'
    private.mkdir()
    token = secrets.token_urlsafe(40)
    (private / 'access-token.txt').write_text(token)
    config = private / 'local.json'
    settings = {'budgets': serve.BUDGETS, 'storage_root': str(tmp_path / 'users'), 'key_file': str(private / 'manifest.key'),
                'token_sha256_users': {hashlib.sha256(token.encode()).hexdigest(): 'operator'}}
    config.write_text(json.dumps(settings))
    assert serve.operator_config(tmp_path) == config
    settings['storage_root'] = str(tmp_path.parent / 'users')
    config.write_text(json.dumps(settings))
    with pytest.raises(ValueError, match='tenant'):
        serve.operator_config(tmp_path)
