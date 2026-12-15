"""Exercise the installed Hub SDK signatures without network or account writes."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import create_autospec

import pytest
from huggingface_hub import HfApi

from backend.app.hub_store import HubStore, INDEX


def test_sdk_contract_and_parent_revision(tmp_path):
    api = create_autospec(HfApi, instance=True)
    api.bucket_info.return_value = SimpleNamespace(private=True, size=0)
    api.repo_info.return_value = SimpleNamespace(private=True, sha='a'*40)
    api.get_paths_info.return_value = []
    hub = HubStore(api, 'test/store', 'test/history', 1024)
    assert hub.head() == ('a'*40, None)
    api.get_bucket_paths_info.return_value = []
    block = b'x'*64
    name = 'b'*64
    hub.put(name, block)
    api.batch_bucket_files.assert_called_once_with('test/store', add=[(block, name)])
    api.get_bucket_paths_info.return_value = [SimpleNamespace(size=len(block))]

    def download(bucket_id, files, raise_on_missing_files):
        assert bucket_id == 'test/store' and files[0][0] == name and raise_on_missing_files
        Path(files[0][1]).write_bytes(block)

    api.download_bucket_files.side_effect = download
    assert hub.read(name) == block
    with pytest.raises(ValueError):
        hub.put(name,b'x'*1025)
    with pytest.raises(ValueError):
        hub.publish('b'*40, block)
    api.create_commit.assert_not_called()
    api.create_commit.return_value = SimpleNamespace(oid='b'*40)
    assert hub.publish('a'*40, block) == 'b'*40
    args = api.create_commit.call_args.kwargs
    assert args['parent_commit'] == 'a'*40 and args['revision'] == 'main'
    assert args['operations'][0].path_in_repo == INDEX
    index = tmp_path/'private'
    index.write_bytes(block)
    api.hf_hub_download.return_value = index
    api.repo_info.return_value = SimpleNamespace(private=True, sha='b'*40)
    api.get_paths_info.return_value = [SimpleNamespace(size=len(block))]
    assert hub.head() == ('b'*40, block)
    assert api.hf_hub_download.call_args.kwargs['revision'] == 'b'*40
    api.repo_info.return_value = SimpleNamespace(private=False, sha='b'*40)
    with pytest.raises(ValueError):
        hub.head()


def test_private_account_output_has_no_credential_fields():
    from deploy.native.account import inspect
    api = create_autospec(HfApi, instance=True)
    api.space_info.return_value = SimpleNamespace(private=True, sdk='gradio')
    api.get_space_runtime.return_value = SimpleNamespace(
        stage='RUNNING', hardware='test', requested_hardware='test')
    api.get_zero_gpu_quota.return_value = SimpleNamespace(
        base=60, remaining=30, resets_at='example', overquota_used=0)
    assert inspect(api,'test/space')['remaining_seconds'] == 30
    api.space_info.return_value.private = False
    with pytest.raises(ValueError):
        inspect(api,'test/space')
    api.get_zero_gpu_quota.assert_called_once()


@pytest.mark.parametrize('action', ['seed', 'serve'])
def test_advisory_blocks_start_and_remote_writes(monkeypatch, action):
    import sys
    from deploy.native import gate, service
    monkeypatch.setattr(service.os, 'getuid', lambda: 1000, raising=False)
    monkeypatch.setattr(sys, 'argv', ['service', action])
    monkeypatch.setenv('SATQUERY_DEVICE', 'cpu')
    monkeypatch.setenv('SATQUERY_STORAGE_REVIEWED', 'private-bucket-v1')
    monkeypatch.setenv('SATQUERY_SEED_APPROVED', 'initial-private-backup')
    monkeypatch.setattr(service, 'installed', lambda: ['test-package'])
    monkeypatch.setattr(gate, 'audit', lambda pin: (pin, ['TEST-ADVISORY']))
    monkeypatch.setattr(service, 'bucket_service', lambda **kw: pytest.fail('accessed storage'))
    mask = service.os.umask(0o077)
    try:
        with pytest.raises(SystemExit, match='native dependency gate'):
            service.main()
    finally:
        service.os.umask(mask)
