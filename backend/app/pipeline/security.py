"""Read-only deployment observations; never authorizes public exposure."""
import base64
import ctypes
import json
import os
from pathlib import Path
import stat
import subprocess

from .files import safe_path, load_signing_key, PipelineError


def permission_observation(path, *, secret=False):
    if os.name=='nt':
        # Fixed script, path passed as an environment value, never shell source.
        script = """$ErrorActionPreference='Stop'; $a=Get-Acl -LiteralPath $env:SATQUERY_AUDIT_PATH;
        $rules=@($a.Access | ForEach-Object { [PSCustomObject]@{
        sid=$_.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value;
        allow=($_.AccessControlType.ToString() -eq 'Allow'); rights=[int]$_.FileSystemRights }});
        [PSCustomObject]@{owner=$a.Owner; protected=$a.AreAccessRulesProtected; rules=$rules} | ConvertTo-Json -Depth 4 -Compress"""
        env=os.environ.copy();env['SATQUERY_AUDIT_PATH']=str(path)
        try:
            result=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',script],
                env=env,capture_output=True,text=True,timeout=15,shell=False,
                creationflags=subprocess.CREATE_NO_WINDOW)
            if result.returncode:raise ValueError('ACL query failed.')
            data=json.loads(result.stdout)
            broad={'S-1-1-0','S-1-5-11','S-1-5-32-545','S-1-5-7'}
            # ReadData for a key; write/create/append/delete/ACL ownership for root.
            risky_bits=1 if secret else (2|4|16|64|256|65536|262144|524288)
            risky=any(r['allow'] and r['sid'] in broad and r['rights'] & risky_bits for r in data['rules'])
            if risky:
                return {'status':'BLOCKED','detail':'Broad-group allow ACE grants sensitive access; effective deny/group analysis remains incomplete.'}
            return {'status':'UNVERIFIED','detail':'Windows ACL queried; no configured broad-group risk found. Effective access, owner/group trust and ancestor ACLs require deployment review.'}
        except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired):
            return {'status':'UNVERIFIED','detail':'Windows ACL inspection unavailable or could not be interpreted reliably.'}
    if os.name=='posix':
        info=path.stat()
        if info.st_uid!=os.getuid() or info.st_mode & 0o077:
            return {'status':'BLOCKED','detail':'POSIX owner/mode permits access outside the current owner.'}
        return {'status':'VERIFIED','detail':'POSIX owner and basic mode restriction checked; extended ACLs are not evaluated.'}
    return {'status':'UNVERIFIED','detail':'Permission audit is unsupported on this platform.'}


def deployment_audit(root, key_file, *, scan_limit=64*1024**2):
    """Never returns key bytes, raw ACL identities, filenames, or parser errors."""
    checks={}
    try:
        root=safe_path(Path(root))
        if not root.is_dir():raise ValueError('Missing root.')
        checks['storage_path']={'status':'VERIFIED','detail':'Existing absolute local path has no observed reparse ancestors.'}
        checks['storage_permissions']=permission_observation(root)
    except (OSError,ValueError):
        checks['storage_path']={'status':'BLOCKED','detail':'Storage location is missing or violates local-path policy.'}
        checks['storage_permissions']={'status':'UNVERIFIED','detail':'Cannot inspect permissions without a valid storage root.'}
        root=None
    key=None
    try:
        key_path=safe_path(Path(key_file))
        key=load_signing_key(key_path)
        checks['signing_key']={'status':'VERIFIED','detail':'Configured key file is accessible and has the required byte length; entropy is not proven.'}
        checks['key_permissions']=permission_observation(key_path,secret=True)
        if root is not None and key_path.resolve().is_relative_to(root.resolve()):
            checks['key_location']={'status':'BLOCKED','detail':'Signing key is inside managed artifact storage.'}
        else:
            checks['key_location']={'status':'VERIFIED','detail':'Signing key is outside the managed root.'}
    except (OSError,ValueError,TypeError):
        checks['signing_key']={'status':'BLOCKED','detail':'Signing key is missing, inaccessible, malformed or uses an unsafe path.'}
        checks['key_permissions']={'status':'UNVERIFIED','detail':'Cannot inspect permissions for an unavailable valid key.'}
        checks['key_location']={'status':'UNVERIFIED','detail':'Cannot establish a valid configured key location.'}
    if root is not None and key is not None:
        remaining=scan_limit
        matched=False
        incomplete=False
        signatures=(key,key.hex().encode(),base64.b64encode(key))
        try:
            for base,dirs,files in os.walk(root,followlinks=False):
                for name in dirs+files:safe_path(Path(base)/name)
                for name in files:
                    path=Path(base)/name
                    if path.suffix.lower() not in ('.json','.log','.txt'):continue
                    size=path.stat().st_size
                    if size>remaining:
                        incomplete=True;continue
                    remaining-=size
                    with path.open('rb') as stream:
                        tail=b''
                        while block:=stream.read(65536):
                            content=tail+block
                            matched |= any(value in content for value in signatures)
                            tail=content[-max(map(len,signatures)):]
        except (OSError,ValueError):incomplete=True
        checks['secret_exposure']={'status':'BLOCKED' if matched else 'UNVERIFIED',
            'detail':'Configured signing key detected in scanned text artifacts.' if matched else
                     ('Scan incomplete; no configured-key match in scanned bytes.' if incomplete else
                      'No configured-key match in scanned JSON/log/text; other secrets, encodings and locations are unverified.')}
    else:
        checks['secret_exposure']={'status':'UNVERIFIED','detail':'Key/root unavailable for bounded secret-exposure scan.'}
    if os.name=='nt':
        try:
            elevated=bool(ctypes.windll.shell32.IsUserAnAdmin())
            checks['worker_identity']={'status':'BLOCKED' if elevated else 'UNVERIFIED',
                'detail':'Current effective token is administrative; workers inherit it.' if elevated else
                         'Current token is not administrative by this check; workers still inherit caller access and privileges.'}
        except (AttributeError,OSError):
            checks['worker_identity']={'status':'UNVERIFIED','detail':'Cannot establish Windows execution privileges.'}
    else:
        checks['worker_identity']={'status':'UNVERIFIED','detail':'No restricted worker identity has been provisioned.'}
    checks['isolation']={'status':'BLOCKED','detail':'No restricted token/container or hard OS memory/disk quota. Resource monitoring is polled.'}
    checks['trust_boundary']={'status':'UNVERIFIED','detail':'ACL exclusivity, filesystem race resistance, local-volume semantics and hostile same-account access are not certified.'}
    checks['rotation']={'status':'BLOCKED','detail':'No key rotation or rollback-resistant external trust anchor; HMAC is not encryption.'}
    return {'schema_version':1,'deployment':'trusted_local_only','public_ready':False,'checks':checks}
