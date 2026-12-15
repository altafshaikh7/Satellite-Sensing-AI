"""Private Hub storage transport. No resource creation, billing or deletion."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from .vault import BLOCK, MAX_INDEX

INDEX = 'state-index.bin'


class HubStore:
    def __init__(self, api, bucket, repo, ceiling):
        if not all(re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_-]+', x) for x in (bucket, repo)):
            raise ValueError('Use dedicated private Hub identifiers')
        if not 0 < ceiling <= 40_000_000_000:
            raise ValueError('Require explicit storage budget')
        self.api, self.bucket, self.repo = api, bucket, repo
        self.ceiling = ceiling
        self.namespace = [bucket, repo]
        self.check()

    def check(self, extra=0):
        bucket = self.api.bucket_info(self.bucket)
        info = self.api.repo_info(self.repo, repo_type='dataset', revision='main', timeout=20)
        if (bucket.private is not True or info.private is not True or not info.sha
                or bucket.size + extra > self.ceiling):
            raise ValueError('Storage privacy, revision or capacity check failed')
        return info.sha

    def head(self):
        revision = self.check()
        records = self.api.get_paths_info(self.repo, [INDEX], repo_type='dataset', revision=revision)
        if not records:
            return revision, None
        if len(records) != 1 or not 0 < records[0].size <= MAX_INDEX:
            raise ValueError('Invalid index size')
        with TemporaryDirectory() as cache:
            path = self.api.hf_hub_download(self.repo, INDEX, repo_type='dataset',
                                            cache_dir=cache, revision=revision)
            return revision, Path(path).read_bytes()

    def publish(self, revision, index):
        from huggingface_hub import CommitOperationAdd
        if self.check() != revision:
            raise ValueError('Replica conflict')
        result = self.api.create_commit(
            self.repo, repo_type='dataset', revision='main', parent_commit=revision,
            operations=[CommitOperationAdd(path_in_repo=INDEX, path_or_fileobj=index)],
            commit_message='Checkpoint encrypted private replica')
        return result.oid

    def exists(self, name):
        if not re.fullmatch('[0-9a-f]{64}', name):
            raise ValueError('Invalid opaque object ID')
        items = list(self.api.get_bucket_paths_info(self.bucket, [name]))
        if not items:
            return False
        if len(items) != 1 or not 28 <= items[0].size <= BLOCK + 28:
            raise ValueError('Invalid block size')
        return True

    def put(self, name, content):
        self.check(len(content))
        if not self.exists(name):
            self.api.batch_bucket_files(self.bucket, add=[(content, name)])

    def read(self, name):
        if not self.exists(name):
            raise ValueError('Missing recovery block')
        with TemporaryDirectory() as directory:
            path = Path(directory)/'block'
            self.api.download_bucket_files(self.bucket, [(name, path)], raise_on_missing_files=True)
            if path.stat().st_size > BLOCK + 28:
                raise ValueError('Oversized recovery block')
            return path.read_bytes()
