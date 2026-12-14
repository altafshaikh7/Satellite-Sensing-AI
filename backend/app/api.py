"""Authenticated loopback application. No public-deployment readiness claim."""
from contextlib import asynccontextmanager
from collections import deque
import time
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import threading
import uuid
import asyncio

from fastapi import FastAPI, Depends, Request, HTTPException, Query as QueryParameter
from fastapi.responses import JSONResponse, Response
from fastapi.exceptions import RequestValidationError
from backend.app.web_static import ExportedFrontend
from starlette.concurrency import run_in_threadpool
from backend.app.pipeline.storage import Storage
from backend.app.pipeline.files import PipelineError, safe_path, inside, remove_owned, load_signing_key
from backend.app.pipeline.locks import FileLock
from backend.app.schemas.pipeline import Budgets, Job
from backend.app.service import AnalysisService, Query
from backend.app.benchmark import DatasetManifest, PredictionSet, evaluate
from backend.app.schemas.raster import Contract
from typing import Literal
from backend.app.local_sessions import LocalSessions, COOKIE
from backend.app.public_errors import public_message
from pydantic import Field
from urllib.parse import unquote


class EvaluationRequest(Contract):
    manifest: DatasetManifest
    predictions: PredictionSet
    split: Literal['validation','test']


class LaunchRequest(Contract):
    ticket: str = Field(min_length=32,max_length=128)


def create_app(root, key, tokens, *, web_directory=None, budgets=None, exclusive=False):
    """tokens maps operator-provisioned SHA256 token digests to local user IDs."""
    root=safe_path(Path(root));root.mkdir(parents=True,exist_ok=True)
    if len(key)!=32 or not tokens:raise ValueError('Explicit 32-byte key and token-digest configuration required.')
    if any(not re.fullmatch('[0-9a-f]{64}',digest) or not re.fullmatch('[a-z][a-z0-9_-]{0,63}',user) for digest,user in tokens.items()):raise ValueError('Invalid authentication configuration.')
    services={};guard=threading.Lock()
    def service_for(user):
        with guard:
            if user not in services:
                private=inside(root,root/user)
                derived=hmac.new(key,('satquery-user-v1:'+user).encode(),'sha256').digest()
                storage=Storage(private,manifest_key=derived,budgets=budgets or Budgets(max_input_bytes=32*1024**2))
                _=storage.state
                services[user]=AnalysisService(storage)
            return services[user]
    @asynccontextmanager
    async def lifetime(_app):
        # Prevent CPU and GPU launchers or maintenance from sharing one store.
        if not exclusive:
            yield
            return
        with FileLock(root, 'application').held():
            yield

    app=FastAPI(lifespan=lifetime,title='SatQuery AI — trusted local',version='0.3.0',docs_url=None,redoc_url=None,openapi_url=None)
    app.state.service_for=service_for
    sessions=LocalSessions(tokens.values())
    app.state.local_sessions=sessions

    # A bounded single-process guard for the local launcher. Never trust proxy headers.
    writes={user:deque() for user in set(tokens.values())}
    exchanges=deque()
    def throttle(events,limit):
        with guard:
            now=time.monotonic()
            while events and events[0]<=now-60:
                events.popleft()
            if len(events)>=limit:
                raise HTTPException(429,'Request budget exhausted.',headers={'Retry-After':'60'})
            events.append(now)

    @app.middleware('http')
    async def local_boundary(request,call_next):
        singleton = ('host', 'origin', 'authorization', 'sec-fetch-site', 'x-satquery-request',
                     'content-type', 'content-length', 'x-raster-name', 'x-raster-extension')
        cookies = [item.partition('=')[0].strip() for header in request.headers.getlist('cookie')
                   for item in header.split(';')]
        if (any(len(request.headers.getlist(key)) > 1 for key in singleton)
                or cookies.count(COOKIE) > 1):
            return JSONResponse({'error': {'code': 'AMBIGUOUS_REQUEST'}}, status_code=400)
        if request.url.hostname not in ('127.0.0.1','localhost','testserver'):
            return JSONResponse({'error':{'code':'INVALID_HOST'}},status_code=403)
        origin=request.headers.get('origin')
        if origin and origin!=str(request.base_url).rstrip('/'):
            return JSONResponse({'error':{'code':'CROSS_ORIGIN_DENIED'}},status_code=403)
        if request.method=='POST' and request.url.path!='/api/images':
            length=request.headers.get('content-length')
            if len(request.headers.getlist('content-length'))!=1 or not re.fullmatch(r'[0-9]{1,12}',length or ''):return JSONResponse({'error':{'code':'CONTENT_LENGTH_REQUIRED'}},status_code=411)
            if int(length)>16384:return JSONResponse({'error':{'code':'REQUEST_TOO_LARGE'}},status_code=413)
        response=await call_next(request)
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Cache-Control']='no-store'
        response.headers['Referrer-Policy']='no-referrer'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        return response

    def authenticated(request:Request):
        auth=request.headers.get('authorization','')
        if 'authorization' not in request.headers and request.cookies.get(COOKIE):
            user=sessions.user(request)
        else:
            if not auth.startswith('Bearer ') or not 32<=len(auth[7:])<=512:
                raise HTTPException(401,'Authentication required.')
            actual=hashlib.sha256(auth[7:].encode()).hexdigest()
            user=next((u for digest,u in tokens.items() if hmac.compare_digest(digest,actual)),None)
            if user is None:raise HTTPException(401,'Authentication required.')
        if request.method not in ('GET','HEAD'):
            throttle(writes[user],120)
        return service_for(user)

    @app.post('/api/session/bootstrap')
    def bootstrap(body:LaunchRequest,request:Request):
        throttle(exchanges,30)
        value=sessions.exchange(request,body.ticket)
        response=JSONResponse({'session':'local','expires_in_seconds':8*3600})
        response.set_cookie(COOKIE,value,max_age=8*3600,httponly=True,samesite='strict',secure=request.url.scheme=='https',path='/api')
        return response

    @app.post('/api/session/logout')
    def logout(request:Request):
        sessions.revoke(request)
        response=JSONResponse({'session':'closed'})
        response.delete_cookie(COOKIE,path='/api',httponly=True,samesite='strict',secure=request.url.scheme=='https')
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        # Pydantic errors can include the original question or launch ticket.
        return JSONResponse({'error': {'code': 'INVALID_REQUEST',
                             'message': 'Check required fields, field types and analysis options.'}},
                            status_code=422)

    @app.exception_handler(PipelineError)
    async def pipeline_error(request,exc):
        # Avoid disclosing local paths, queries or native decoder exception details.
        status=404 if exc.code=='NOT_FOUND' else 409
        return JSONResponse({'error':{'code':exc.code,'message':public_message(exc.code)}},status_code=status)

    @app.exception_handler(Exception)
    async def unexpected(request,exc):
        return JSONResponse({'error':{'code':'INTERNAL_ERROR','message':'Operation failed; no success is inferred.'}},status_code=500)

    @app.get('/api/status')
    def status(service=Depends(authenticated)):
        return {'service':'SatQuery AI','public_ready':False,'model_execution_available':any(c['available'] for c in capabilities(service)),'upload_limit_bytes':service.storage.budgets.max_input_bytes}

    @app.post('/api/evaluations/score')
    def score(request:EvaluationRequest,service=Depends(authenticated)):
        try:report=evaluate(request.manifest,request.predictions,request.split)
        except ValueError:raise HTTPException(422,'Evaluation references or splits are incompatible.') from None
        return {**report,'provenance':'user_supplied_predictions','inference_reproduced':False,
                'warning':'Scoring supplied answers does not verify model execution, dataset origin or geographic independence.'}

    @app.get('/api/images')
    def images(service=Depends(authenticated)):
        return service.assets(payload=True)

    @app.get('/api/images/deletions')
    def pending_deletions(service=Depends(authenticated)):
        with service.storage.state.transaction(read_only=True) as db:
            return [{'image_id':r['image_id'],'status':r['status']} for _,r in
                    service.storage.state.records(db,'image-deletion:') if r['status']=='deleting']

    @app.get('/api/overview')
    def overview(service=Depends(authenticated)):
        with service.storage.state.transaction(read_only=True) as db:
            jobs=[r for _,r in service.storage.state.records(db,'job:')]
            analyses=service.storage.state.records(db,'analysis:')
            assets=service.storage.state.records(db,'asset:')
        return {'assets':len(assets),'analyses':len(analyses),
                'jobs':{state:sum(j['lifecycle']==state for j in jobs) for state in ('queued','active','completed','failed','cancelled','interrupted','retired')},
                'storage':service.storage.state.snapshot()}

    @app.get('/api/analyses')
    def history(offset:int=QueryParameter(0,ge=0),limit:int=QueryParameter(25,ge=1,le=100),service=Depends(authenticated)):
        with service.storage.state.transaction(read_only=True) as db:
            records=[r for _,r in service.storage.state.records(db,'analysis:')]
            records.sort(key=lambda r:(r['created_at'],r['analysis_id']),reverse=True)
            items=[]
            for record in records[offset:offset+limit]:
                plan=service.storage.state.get(db,'plan:'+record['plan_id'])
                jobs=[service.storage.state.job(db,j) for j in record['jobs']]
                items.append({**record,'tasks':[s['task'] for s in plan['steps']],
                    'image_ids':list(plan['input_hashes']), 'states':[j.lifecycle for j in jobs]})
        return {'items':items,'total':len(records),'offset':offset,'limit':limit}

    @app.post('/api/pairs/validate')
    def pair(job:Job,service=Depends(authenticated)):
        from backend.app.geospatial.pair_validator import validate_pair
        from backend.app.schemas.raster import ValidationResult
        if job.operation!='align':raise HTTPException(422,'An ordered alignment pair is required.')
        return validate_pair([ValidationResult(metadata=service.image(i)[0].file_metadata) for i in job.image_ids],workflow=job.workflow)

    @app.get('/api/images/{image_id}/download')
    def original(image_id:str,service=Depends(authenticated)):
        from fastapi.responses import FileResponse
        manifest,path=service.image(image_id)
        return FileResponse(path,media_type='image/tiff',filename=f'satquery-{manifest.image_id}.tif')

    @app.get('/api/images/{image_id}')
    def image(image_id:str,service=Depends(authenticated)):
        return service.asset_payload(service.image(image_id)[0])

    @app.delete('/api/images/{image_id}')
    def delete_image(image_id:str,service=Depends(authenticated)):
        return service.delete_image(image_id)

    @app.post('/api/images',status_code=201)
    async def upload(request:Request,service=Depends(authenticated)):
        suffix=request.headers.get('x-raster-extension','').lower()
        if suffix not in ('.tif','.tiff'):raise HTTPException(415,'Only TIFF/GeoTIFF uploads; benchmark enrollment is operator-only.')
        raw_name=request.headers.get('x-raster-name','upload'+suffix)
        if len(raw_name)>2160:raise HTTPException(422,'Invalid display filename.')
        try:display_name=unquote(raw_name,errors='strict')
        except UnicodeError:raise HTTPException(422,'Invalid display filename.') from None
        if not 1<=len(display_name)<=240 or any(ord(c)<32 or c in '/\\:' for c in display_name) or not display_name.lower().endswith(suffix):
            raise HTTPException(422,'Invalid display filename; submit a plain TIFF filename.')
        storage=service.storage;identity=uuid.uuid4().hex
        folder=inside(storage.root,storage.root/'temporary'/identity)
        limit=storage.budgets.max_input_bytes
        declared=request.headers.get('content-length')
        if declared is not None:
            if len(request.headers.getlist('content-length'))!=1 or not re.fullmatch(r'[0-9]{1,12}',declared):
                raise HTTPException(400,'Invalid upload length.')
            if int(declared)>limit:
                raise HTTPException(413,'Upload exceeds configured limit.')
        lock=FileLock(storage.root,'stage-'+identity)
        if not lock.acquire():raise HTTPException(409,'Upload busy.')
        reserved=False
        try:
            with storage.state.transaction() as db:
                storage.state.reserve(db,identity,limit,['temporary/'+identity,'inputs/'+identity],identity,'stage');reserved=True
            folder.mkdir();path=folder/('upload'+suffix);total=0
            with path.open('xb') as stream:
                async with asyncio.timeout(storage.budgets.timeout_seconds):
                    async for chunk in request.stream():
                        total+=len(chunk)
                        if total>limit:raise HTTPException(413,'Upload exceeds configured limit.')
                        stream.write(chunk)
            if not total:raise HTTPException(422,'Empty upload.')
            if declared is not None and total != int(declared):
                raise HTTPException(400,'Incomplete upload.')
            manifest=await run_in_threadpool(storage.stage,path)
            service.enroll(manifest,display_name=display_name)
            return service.asset_payload(manifest)
        except TimeoutError:
            raise HTTPException(408,'Upload timed out.') from None
        finally:
            remove_owned(storage.root,folder)
            if reserved:
                with storage.state.transaction() as db:storage.state.release(db,identity)
            lock.release()

    @app.get('/api/images/{image_id}/preview')
    def preview(image_id:str,service=Depends(authenticated)):
        import base64
        service.image(image_id)
        result=service.executor.execute(Job(operation='preview',image_ids=[image_id]))
        if not result.success:raise PipelineError(result.error.code,'Preview failed.')
        return Response(base64.b64decode(result.validation['png_base64']),media_type='image/png',headers={'X-Preview-Meaning':'First-band contrast-stretched visualization; not AI or calibrated RGB'})

    @app.post('/api/plans')
    def plan(query:Query,service=Depends(authenticated)):return service.plan(query)

    @app.post('/api/operations/plan')
    def operation(job:Job,service=Depends(authenticated)):return service.plan_operation(job)

    @app.get('/api/analyses/{identity}/artifacts/{step}/{artifact}')
    def artifact(identity:str,step:int,artifact:int,service=Depends(authenticated)):
        from fastapi.responses import FileResponse
        analysis=service.record('analysis',identity)
        if not 0<=step<len(analysis['jobs']):raise HTTPException(404,'Artifact not found.')
        job=service.executor.lifecycle.get(analysis['jobs'][step])
        if job.lifecycle!='completed':raise HTTPException(409,'Result is not completed.')
        result=service.executor.lifecycle._result(job)
        if not 0<=artifact<len(result.outputs):raise HTTPException(404,'Artifact not found.')
        path=inside(service.storage.root,service.storage.root/result.outputs[artifact].relative_path)
        suffix='.png' if path.name in ('change-mask.png','change-overlay.png') else '.tif'
        return FileResponse(path,media_type='image/png' if suffix=='.png' else 'image/tiff',filename=f'satquery-{step}-{artifact}{suffix}')

    @app.post('/api/plans/{plan_id}/submit',status_code=201)
    def submit(plan_id:str,service=Depends(authenticated)):return service.submit(plan_id)

    @app.get('/api/analyses/{identity}')
    def trace(identity:str,service=Depends(authenticated)):return service.trace(identity)

    @app.post('/api/analyses/{identity}/run')
    def run(identity:str,service=Depends(authenticated)):return service.run(identity)

    @app.post('/api/analyses/{identity}/cancel')
    def cancel(identity:str,service=Depends(authenticated)):return service.cancel(identity)

    @app.post('/api/analyses/{identity}/retry')
    def retry(identity:str,service=Depends(authenticated)):return service.retry(identity)

    @app.get('/api/analyses/{identity}/report')
    def report(identity:str,service=Depends(authenticated)):
        return Response(json.dumps(service.trace(identity),allow_nan=False),media_type='application/json',
                        headers={'Content-Disposition':'attachment; filename="satquery-analysis.json"'})

    @app.get('/api/capabilities')
    def capabilities(service=Depends(authenticated)):
        with service.storage.state.transaction(read_only=True) as db:records=service.storage.state.records(db,'model:')
        return [{'model_id':r['metadata']['model_id'],'version':r['metadata']['version'],'tasks':r['metadata']['tasks'],
                 'inputs':r['metadata']['inputs'],'preprocessing_version':r['metadata']['preprocessing_version'],
                 'runtime':r['metadata']['runtime'],
                 **service.registry.status(r['metadata']['model_id'],r['metadata']['version'])} for _,r in records]

    if web_directory and Path(web_directory).is_dir():app.mount('/',ExportedFrontend(web_directory),name='workspace')
    return app


def configured_app():
    config=safe_path(Path(os.environ['SATQUERY_CONFIG']))
    with config.open(encoding='utf-8') as stream:settings=json.load(stream)
    key=load_signing_key(settings['key_file'])
    budgets=Budgets.model_validate(settings['budgets']) if 'budgets' in settings else None
    return create_app(settings['storage_root'],key,settings['token_sha256_users'],web_directory=settings.get('web_directory'),budgets=budgets,exclusive=True)
