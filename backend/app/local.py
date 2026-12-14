"""Explicit local provisioning and loopback launch; no global settings changes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
from backend.app.pipeline.files import safe_path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['init','serve','import-model','recover'])
    parser.add_argument('--config',default=str(Path(__file__).resolve().parents[2]/'secrets'/'local.json'))
    parser.add_argument('--user',default='operator')
    parser.add_argument('--source');parser.add_argument('--manifest');parser.add_argument('--approval')
    parser.add_argument('--port',type=int,default=8000)
    parser.add_argument('--open-browser',action='store_true',help='Open a one-time local launch link; no sign-in form required.')
    args=parser.parse_args();repo=Path(__file__).resolve().parents[2]
    config=safe_path(Path(args.config).absolute())
    if args.action=='init':
        if os.name == 'posix':
            # This CLI exits after init. Restrict all newly created credentials.
            os.umask(0o077)
        if config.exists():raise SystemExit('Configuration already exists; refusing to overwrite credentials.')
        directory=safe_path(config.parent);directory.mkdir(parents=True,exist_ok=True)
        keyfile=directory/'manifest.key';tokenfile=directory/'access-token.txt'
        if keyfile.exists() or tokenfile.exists():raise SystemExit('Credential files already exist; explicit operator reconciliation required.')
        token=secrets.token_urlsafe(32)
        with keyfile.open('xb') as stream:stream.write(secrets.token_bytes(32))
        with tokenfile.open('x',encoding='utf-8') as stream:stream.write(token)
        settings={'storage_root':str(repo/'artifacts'/'local-users'),'key_file':str(keyfile),
                  'token_sha256_users':{hashlib.sha256(token.encode()).hexdigest():args.user},
                  'web_directory':str(repo/'apps'/'web'/'out')}
        with config.open('x',encoding='utf-8') as stream:json.dump(settings,stream,indent=2)
        print('Local configuration created. Token is in the adjacent access-token.txt; keep credentials private. ACL isolation is not certified.')
        return
    if not config.is_file():
        raise SystemExit('Local configuration is missing. First run the project interpreter with -m backend.app.local init (and the same --config, if specified), then serve --open-browser. Existing secrets are never overwritten.')
    os.environ['SATQUERY_CONFIG']=str(config)
    from backend.app.api import configured_app
    try:app=configured_app()
    except (OSError,ValueError,KeyError):raise SystemExit('Local configuration/key is missing or invalid. Check the existing private configuration; do not overwrite it. See docs/LOCAL_APPLICATION.md.') from None
    if args.action=='serve':
        import uvicorn
        if not 1<=args.port<=65535:parser.error('Port must be 1..65535.')
        if args.open_browser:
            import socket, threading, webbrowser
            try:
                listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
                if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):listener.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
                listener.bind(('127.0.0.1',args.port))
            except OSError:raise SystemExit('Local port is unavailable. Stop the existing server or select a different --port; no launch credential was sent.') from None
            app.state.local_sessions.enabled=True
            try:ticket=app.state.local_sessions.issue(args.user)
            except ValueError as exc:listener.close();raise SystemExit(str(exc)) from None
            from contextlib import asynccontextmanager
            previous_lifespan=app.router.lifespan_context
            @asynccontextmanager
            async def local_lifespan(application):
                async with previous_lifespan(application):
                    timer=threading.Timer(1,lambda:webbrowser.open(f'http://127.0.0.1:{args.port}/#launch={ticket}'))
                    timer.daemon=True;timer.start()
                    try:yield
                    finally:timer.cancel()
            app.router.lifespan_context=local_lifespan
            print('Starting authenticated local workspace. A single-use launch link opens in your browser; the credential is not printed.')
            try:uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=args.port,access_log=False,proxy_headers=False)).run(sockets=[listener])
            finally:listener.close()
        else:uvicorn.run(app,host='127.0.0.1',port=args.port,access_log=False,proxy_headers=False)
    elif args.action=='recover':
        print(json.dumps(app.state.service_for(args.user).executor.lifecycle.recover()))
    else:
        if not all((args.source,args.manifest,args.approval)):parser.error('import-model requires --source, --manifest and --approval')
        from backend.app.ai.importer import import_model
        metadata=json.loads(Path(args.manifest).read_text(encoding='utf-8'))
        approval=json.loads(Path(args.approval).read_text(encoding='utf-8'))
        result=import_model(app.state.service_for(args.user).storage,Path(args.source).absolute(),metadata,approval)
        print(json.dumps(result))


if __name__=='__main__':main()
