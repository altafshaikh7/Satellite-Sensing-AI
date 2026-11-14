"""Operator-only exact-version Kaggle discovery and bounded quarantine acquisition.
No import, extraction, approval or model execution is implicit.
"""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path, PurePosixPath
import re
import time
from urllib.parse import urlsplit
import uuid
import zipfile
import httpx
from backend.app.pipeline.files import PipelineError, safe_path

NOTEBOOK='altafshaikh7781/satquery-ai-training'
CLIENT_VERSION='2.2.5'

def validate_url(url):
    p=urlsplit(url)
    if p.scheme!='https' or p.username or p.password or p.port not in (None,443) or not (p.hostname=='storage.googleapis.com' or (p.hostname or '').endswith('.storage.googleapis.com')):
        raise PipelineError('DOWNLOAD_ORIGIN','Only HTTPS Google storage output URLs are accepted; other hosts need review.')
    return url

def discover(version,notebook=NOTEBOOK):
    if not re.fullmatch(r"altafshaikh7781/[a-z0-9][a-z0-9-]{2,100}",notebook):raise PipelineError("KAGGLE_NOTEBOOK","Explicit owned notebook required.")
    if type(version) is not int or version<1:raise PipelineError('MODEL_VERSION','An exact saved notebook version is required.')
    from backend.app.ai.kaggle_auth import credential_available
    if not credential_available():
        raise PipelineError('KAGGLE_AUTH_REQUIRED','Configure Kaggle credentials privately; no token is accepted as a command argument.')
    try:
        if importlib.metadata.version('kaggle')!=CLIENT_VERSION:raise PipelineError('KAGGLE_CLIENT_VERSION','Reviewed Kaggle client 2.2.5 required.')
    except importlib.metadata.PackageNotFoundError as exc:raise PipelineError('KAGGLE_DEPENDENCY','Reviewed optional Kaggle client is not installed.') from exc
    from kaggle.api.kaggle_api_extended import KaggleApi
    from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest
    api=KaggleApi();api.authenticate();items=[];token=None
    with api.build_kaggle_client() as client:
        for _ in range(100):
            req=ApiListKernelSessionOutputRequest();req.user_name=notebook.split('/')[0];req.kernel_slug=notebook.split('/')[1]
            req.version_label=api._kernel_version_label(str(version));req.page_size=100
            if token:req.page_token=token
            response=client.kernels.kernels_api_client.list_kernel_session_output(req)
            items.extend({'name':item.file_name,'url':item.url} for item in response.files or [])
            token=response.next_page_token
            if not token:return items
    raise PipelineError('DISCOVERY_LIMIT','Output pagination exceeded the review budget.')

def inspect_archive(path,member,expected,max_expanded=2*1024**3):
    if not re.fullmatch('[0-9a-f]{64}',expected):raise PipelineError('MODEL_HASH','Expected checkpoint SHA-256 required.')
    with zipfile.ZipFile(path) as archive:
        entries=archive.infolist()
        if len(entries)>2048 or sum(x.file_size for x in entries)>max_expanded:raise PipelineError('ARCHIVE_LIMIT','Archive inventory exceeds budget.')
        seen=set()
        for item in entries:
            name=item.filename;parts=PurePosixPath(name).parts
            if name.startswith('/') or '\\' in name or ':' in name or '..' in parts or not parts or name.casefold() in seen or ((item.external_attr>>16)&0o170000)==0o120000:
                raise PipelineError('UNSAFE_ARCHIVE','Unsafe or duplicate archive member.')
            seen.add(name.casefold())
        names={item.filename:item for item in entries}
        if member not in names or not member.endswith('.safetensors'):raise PipelineError('CHECKPOINT_MISSING','Expected safetensors member is absent.')
        digest=hashlib.sha256();total=0
        with archive.open(member) as stream:
            while block:=stream.read(1024**2):
                total+=len(block)
                if total>max_expanded:raise PipelineError('ARCHIVE_LIMIT','Expanded member exceeds budget.')
                digest.update(block)
        if digest.hexdigest()!=expected:raise PipelineError('MODEL_INTEGRITY','Checkpoint hash does not match the reviewed expectation.')
        return {'checkpoint_member':member,'checkpoint_sha256':expected,'checkpoint_bytes':total,'members':[i.filename for i in entries],'approved':False,'runtime_verified':False}

def acquire(url,directory,member,expected,*,maximum_bytes=1024**3,transport=None):
    validate_url(url)
    root=safe_path(Path(directory).absolute());root.mkdir(parents=True,exist_ok=True)
    folder=safe_path(root/uuid.uuid4().hex);folder.mkdir();path=folder/'external.zip'
    digest=hashlib.sha256();total=0;deadline=time.monotonic()+600
    try:
        with httpx.Client(timeout=30,follow_redirects=False,trust_env=False,transport=transport) as client:
            with client.stream('GET',url) as response:
                response.raise_for_status()
                with path.open('xb') as stream:
                    for block in response.iter_bytes(1024**2):
                        total+=len(block)
                        if total>maximum_bytes or time.monotonic()>deadline:raise PipelineError('DOWNLOAD_LIMIT','Download byte/time budget exceeded.')
                        stream.write(block);digest.update(block)
        report=inspect_archive(path,member,expected)
        report.update(archive_sha256=digest.hexdigest(),archive_bytes=total,notebook=NOTEBOOK)
        path.chmod(0o444)
        return folder,report
    except Exception:
        # Preserve quarantined failure evidence; never register or execute partial bytes.
        with (folder/'FAILED.txt').open('x') as stream:stream.write('Acquisition or validation failed. Not approved; do not import.')
        raise

def main():
    p=argparse.ArgumentParser();p.add_argument('--version',type=int,required=True);p.add_argument('--notebook',default=NOTEBOOK);p.add_argument('--file');p.add_argument('--member');p.add_argument('--sha256');p.add_argument('--directory',default='artifacts/quarantine');args=p.parse_args()
    try:
        items=discover(args.version,args.notebook)
        if not args.file:
            print(json.dumps({'notebook':args.notebook,'version':args.version,'files':[i['name'] for i in items]}));return
        if not args.member or not args.sha256:p.error('Acquisition requires --member and --sha256.')
        matches=[i for i in items if i['name']==args.file]
        if len(matches)!=1:raise PipelineError('OUTPUT_UNAVAILABLE','Exact artifact is not uniquely present in this saved version.')
        folder,report=acquire(matches[0]['url'],args.directory,args.member,args.sha256)
        report.update(notebook=args.notebook,version=args.version,output_name=args.file)
        with (folder/'acquisition.json').open('x',encoding='utf-8') as stream:json.dump(report,stream,indent=2)
        print(json.dumps({'status':'quarantined','directory':str(folder),'approved':False}))
    except PipelineError as exc:raise SystemExit(exc.code+': '+str(exc)) from None
    except Exception:raise SystemExit('KAGGLE_REMOTE_FAILURE: discovery/download failed; no artifact approved. Credentials and signed URLs are not logged.') from None

if __name__=='__main__':main()
