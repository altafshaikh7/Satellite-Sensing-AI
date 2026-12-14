"""Trusted-local bounded workflow service, reusing the durable pipeline."""
import re
import time
import uuid
from typing import Literal
from pydantic import Field, model_validator
from backend.app.schemas.raster import Contract, ValidationResult, PairStatus
from backend.app.schemas.pipeline import Job
from backend.app.schemas.models import InferenceRequest
from backend.app.pipeline.files import PipelineError
from backend.app.pipeline.jobs import JobExecutor
from backend.app.pipeline.locks import FileLock
from backend.app.ai.registry import ModelRegistry
from backend.app.geospatial.pair_validator import validate_pair
from backend.app.image_management import assert_live_assets, delete_image


class Query(Contract):
    question: str | None = Field(default=None,min_length=1,max_length=4096)
    image_ids: list[str] = Field(min_length=1,max_length=2)
    answer_kind: Literal['free_text','binary','mcq'] = 'free_text'
    options: list[str] = Field(default_factory=list,max_length=32)
    task: Literal['vqa','change_vqa','change_detection','sar_interpretation','optical_sar'] | None = None
    fusion_task: Literal['binary','mcq','diagnostic','caption','official_caption'] | None = None
    prealigned: bool = Field(default=False,strict=True)
    encoded_order_confirmed: bool = Field(default=False,strict=True)


    @model_validator(mode='after')
    def require_question(self):
        if self.task=='optical_sar' or (self.task is None and classify(self.question or '')[0] in (['optical_sar'], ['pair_presence']) and self.fusion_task):
            if not self.fusion_task or self.answer_kind!='free_text' or self.options:
                raise ValueError('Specify the Fusion task and include any choices in the question.')
        elif self.fusion_task or self.prealigned or self.encoded_order_confirmed:
            raise ValueError('Fusion flags require an opticalâ€“SAR workflow.')
        if self.task!='change_detection' and (not self.question or not self.question.strip()):
            raise ValueError('This task requires a nonblank question.')
        return self


def clauses(text):
    return [part.strip() for part in re.split(r'\s+(?:and then|then)\s+|;',text.strip(),flags=re.I)]


SPECTRAL = {'ndvi','ndwi','mndwi','ndbi','savi','evi','nbr','ndre','true_color','false_color','delta_ndvi'}


def spectral_intent(clause):
    indices=set(re.findall(r'\b(ndvi|ndwi|mndwi|ndbi|savi|evi|nbr|ndre)\b',clause))
    for color in ('true','false'):
        if re.search(r'\b'+color+r'[- ]colou?r\b',clause):
            indices.add(color+'_color')
    if re.search(r'\b(dense vegetation|vegetation[- ]index|vegetation conditions)\b',clause):
        indices.add('ndvi')
    if 'water' in clause and 'spectral' in clause and not indices:
        indices.add('ndwi')
    if indices=={'ndvi'} and re.search(r'\b(compare|between|delta|difference)\b',clause):
        return {'delta_ndvi'}
    return indices


def spectral_threshold(prompt):
    text=prompt.lower().rstrip(" ?.!")
    if '%' in text or re.search(r'\b(?:below|less than|at least|at most|under)\b',text):
        raise PipelineError('INVALID_THRESHOLD','Only a single strict upper exceedance is supported.')
    match=re.search(r'(?:\b(?:above|exceeding|greater than|over)\s*|>\s*)(-?(?:\d+(?:\.\d+)?|\.\d+))(?![\w.%])',text)
    if match and -2<=float(match[1])<=2 and len(re.findall(r'[-+]?(?:\d*\.)?\d+',text))==1:
        return float(match[1])
    if re.search(r'[<>%]|\b(percentage|threshold|above|below|exceeding|greater than)\b',text):
        raise PipelineError('INVALID_THRESHOLD','Specify a numeric threshold such as NDVI above 0.5.')
    return None


def classify(text):
    """Conservative lexical routing, with explicit ambiguity rather than guesses."""
    text=text.strip().lower()
    if not text: return [],'AMBIGUOUS_QUERY'
    if re.search(r'\b(execute|shell|python|powershell|download|delete|weather|forecast|when will|will there be)\b',text):
        return [],'UNSUPPORTED_QUERY'
    parts=clauses(text)
    if len(parts)>4:return [],'WORKFLOW_LIMIT'
    tasks=[]
    for clause in parts:
        # Intent alone does not establish sensor identity or temporal order.
        if re.fullmatch(r'(?:using|in|from) both images,?\s+(?:is|are) [\w -]+ (?:present|visible)\??', clause):
            tasks.append('pair_presence')
            continue
        spectral=spectral_intent(clause)
        if spectral and re.search(r'\b(verified|area in|hectares|square metres|acres)\b',clause):
            return [],'UNSUPPORTED_QUERY'
        if spectral and not re.search(r'\b(highlight|locate|outline|bounding box|verified|area in|hectares)\b',clause):
            if len(spectral)!=1 or re.search(r'\b(fusion|sar|metadata|crs)\b',clause):
                return [],'AMBIGUOUS_QUERY'
            tasks.extend(spectral)
            continue
        matches=[]
        for task,pattern in (
            ('statistics',r'\b(statistics|histogram|valid pixels|(?:mean|average) (?:pixel |vv |vh |band )?intensity)\b'),
            ('ndvi',r'\bndvi\b'),
            ('ndwi',r'\bndwi\b'),
            ('inspect',r'\b(metadata|crs|resolution|bands|inspect)\b'),
            ('caption',r'\b(describe|caption|summari[sz]e)\b'),
            ('grounding',r'\b(highlight|locate|locali[sz]e|bounding box(?:es)?|outline|draw a box around)\b|^(?:please )?ground\b'),
            ('change_detection',r'\b(change mask|segment changes|map changed pixels|change map|map the changes|show changed pixels)\b'),
            ('change_vqa',r'\b(change[ds]?|before|after|increased?|decreased?|unchanged|expanded|shrank|grew|did .{1,80} (?:grow|shrink|expand))\b'),
            ('optical_sar',r'\b(fusion|joint|optical and sar)\b'),
            ('sar_interpretation',r'\b(sar|polarization|backscatter)\b'),
            ('multispectral_interpretation',r'\b(multispectral|swir|nir)\b')):
            if re.search(pattern,clause):matches.append(task)
        if not matches and re.match(r'^where (?:is|are)\b', clause):
            matches=['vqa' if re.search(r'\brelative to\b',clause) else 'grounding']
        if set(matches)=={'caption','sar_interpretation'}:
            matches=['sar_interpretation']
        if 'grounding' in matches:
            # Never substitute a generic change mask for a semantic region request.
            matches=['grounding']
        if 'change_detection' in matches:matches=[m for m in matches if m!='change_vqa']
        if 'optical_sar' in matches:matches=[m for m in matches if m!='sar_interpretation']
        if 'statistics' in matches and 'sar_interpretation' in matches and 'intensity' in clause:
            matches.remove('sar_interpretation')
        if len(matches)>1:return [],'AMBIGUOUS_QUERY'
        if not matches:
            if re.match(r'^(is|are|what|how many|does|do|which|can you see)\b',clause):matches=['vqa']
            else:return [],'AMBIGUOUS_QUERY'
        tasks.append(matches[0])
    return tasks,None


def route(query,modalities):
    if query.task:
        return [(query.task,query.question)],None
    tasks,error=classify(query.question)
    if error:
        return [],error
    steps=[]
    for task,part in zip(tasks,clauses(query.question),strict=True):
        if task=='pair_presence':
            if len(tasks)!=1 or len(query.image_ids)!=2 or modalities!=['optical','sar']:
                return [],'AMBIGUOUS_QUERY'
            task='optical_sar'
        if task in ('vqa','caption') and modalities==['sar']:
            task='sar_interpretation'
        if task=='caption' and modalities==['optical']:
            # The approved optical adapter accepts descriptive prompts via VQA.
            task='vqa'
        steps.append((task,part))
        if task=='change_vqa' and re.search(r'\bwhere\b',part,re.I):
            steps.append(('change_detection',None))
    if len(steps)>4:
        return [],'WORKFLOW_LIMIT'
    return steps,None


def assessment(result):
    """Review generated claims without modifying persisted predictions."""
    if not result or not result.get('success'):
        return None
    if not result.get('prediction'):
        if result.get('validation',{}).get('operation') in SPECTRAL:
            v=result['validation']
            if not v['valid_pixels']:
                return 'Abstained. No jointly valid reflectance observations.'
            if v.get('above_percent') is not None:
                return f"Measured {v['above_percent']:.2f}% of valid pixels above {v['threshold']}. Exploratory threshold only."
            return 'Deterministic spectral evidence. High index values alone cannot confirm land-cover identity.'
        if result.get('validation',{}).get('operation')=='statistics':
            return 'Measured raw samples per band. See valid counts and means below. No calibrated backscatter or area inferred.'
        return None
    record=result['prediction']
    raw=record['prediction']
    question=(record.get('question') or '').casefold()
    answer=(raw.get('answer') or '').casefold().strip(' .')
    if raw['task']=='vqa' and 'rural' in question and 'urban' in question and answer not in ('rural','urban'):
        return 'Abstained. The raw answer does not select rural or urban.'
    if raw['task']=='vqa' and 'how many' in question and not re.fullmatch('[0-9]+',answer):
        return 'Abstained. The model did not return an integer count.'
    if raw['task']=='change_vqa' and re.search(r'\b(increased?|grew|grow)\b',question) and re.search(r'\b(decreased?|shrank|shrink)\b',question):
        if not re.fullmatch(r'(increased?|decreased?|(?:remained? )?unchanged)',answer):
            return 'Abstained: the answer does not give one unambiguous change direction.'
    if raw['task']=='optical_sar':
        env=record.get('provenance',{}).get('execution_environment',{})
        if 'encoded_green_mean' in env and 'encoded_vv_mean' in env:
            return (f"Measured encoded means (0–255): green {float(env['encoded_green_mean']):.4f}, "
                    f"VV {float(env['encoded_vv_mean']):.4f}. These are stored intensities, not reflectance or dB. "
                    "Use these measurements for intensity checks. Generated labels remain unverified.")
        return 'Intensity unverified. Run Statistics on each input for raw band means.'
    if raw['task']=='sar_interpretation' and re.search(r'\b(water|lake|river|flood|reservoir)\w*\b',question+' '+answer):
        return 'Water detection is unreliable on positive controls. Confirm against independent observations.'
    if raw['task']=='change_detection':
        return 'Generic predicted change mask only. Class identity and changed area are not established.'
    if raw['task'] in ('vqa','caption') and re.search(
            r'\b(?:located in|finland|ireland|austria|sqm|coordinates?|latitude|longitude|winter|spring|summer|autumn|season|hectares?|acres?|square (?:kilo)?met(?:er|re)s?)\b|\d\s*(?:ha|km²|m²)\b',answer):
        return 'Abstained on location, season or area claims. Check acquisition metadata and independent measurements before citing them.'
    return 'Uncalibrated prediction. Verify location, season, quantities and semantic claims independently.'


class AnalysisService:
    def __init__(self,storage):
        self.storage=storage
        self.executor=JobExecutor(storage)
        self.registry=ModelRegistry(storage)

    def assets(self, *, payload=False):
        with self.storage.state.transaction() as db:
            deleting={name.split(':',1)[1] for name,_ in self.storage.state.records(db,'image-deletion:')}
            records=[item for _,item in self.storage.state.records(db,'asset:') if item['image_id'] not in deleting]
            # Serialize listing against deletion intent and finalization. Return a
            # coherent snapshot instead of re-reading deleted registry rows later.
            manifests=[self.storage.load(item['image_id'])[0] for item in records]
            return [{**m.model_dump(mode='json'),'display_name':r.get('display_name') or m.original_filename_untrusted}
                    for m,r in zip(manifests,records)] if payload else manifests

    def enroll(self,manifest,display_name=None):
        with self.storage.state.transaction() as db:
            self.storage.state.put(db,'asset:'+manifest.image_id,{'image_id':manifest.image_id,'display_name':display_name})
        return manifest

    def asset_payload(self,manifest):
        with self.storage.state.transaction() as db:
            record=self.storage.state.get(db,'asset:'+manifest.image_id)
        return {**manifest.model_dump(mode='json'),'display_name':record.get('display_name') or manifest.original_filename_untrusted}

    def image(self,identity):
        if not re.fullmatch('[0-9a-f]{32}',identity):raise PipelineError('NOT_FOUND','Image not found.')
        with self.storage.state.transaction() as db:
            assert_live_assets(self.storage,db,[identity])
            if not db.execute('SELECT 1 FROM records WHERE name=?',('asset:'+identity,)).fetchone():
                raise PipelineError('NOT_FOUND','Image not found.')
            self.storage.state.get(db,'asset:'+identity)
        return self.storage.load(identity)

    def delete_image(self,identity):
        return delete_image(self,identity)

    def plan(self,query):
        query=Query.model_validate(query)
        manifests=[self.image(i)[0] for i in query.image_ids]
        tasks,error=route(query,[m.file_metadata.modality for m in manifests])
        steps=[]
        for index,(task,prompt) in enumerate(tasks):
            step={'index':index,'task':task,'depends_on':list(range(index)), 'job':None,'error':None}
            try:
                paired=task in ('change_detection','change_vqa','optical_sar','delta_ndvi')
                if len(manifests)!=(2 if paired else 1):raise PipelineError('INPUT_COUNT','Task needs a single image or its explicit ordered pair.')
                if paired and manifests[0].sha256==manifests[1].sha256 and task=='change_vqa':
                    raise PipelineError('PAIR_INCOMPATIBLE','Identical input bytes cannot establish temporal change. Select two distinct dates.')
                if task=='optical_sar':
                    from backend.app.ai.fusion import prepare, confirm
                    confirm(query,prepare(manifests))
                elif paired:
                    checked=validate_pair([ValidationResult(metadata=m.file_metadata) for m in manifests],workflow='optical_sar' if task=='optical_sar' else 'bitemporal')
                    if checked.status!=PairStatus.COMPATIBLE:raise PipelineError('PAIR_INCOMPATIBLE','Pair metadata or alignment is incompatible.')
                if task=='sar_interpretation' and manifests[0].file_metadata.modality!='sar':raise PipelineError('MODALITY_MISMATCH','SAR input required.')
                if task=='multispectral_interpretation' and manifests[0].file_metadata.modality!='multispectral':raise PipelineError('MODALITY_MISMATCH','Multispectral input required.')
                if task in SPECTRAL:
                    from backend.app.geospatial.indices import validate_inputs
                    validate_inputs([m.file_metadata for m in manifests],task)
                    threshold=spectral_threshold(prompt)
                    if threshold is not None and task.endswith('_color'):
                        raise PipelineError('INVALID_THRESHOLD','An index is required for thresholding.')
                    job=Job(operation=task,image_ids=query.image_ids,threshold=threshold)
                elif task in ('inspect','statistics'):job=Job(operation=task,image_ids=query.image_ids)
                else:
                    if task=='sar_interpretation':
                        from backend.app.ai.sar import prepare_sar
                        prepare_sar(manifests[0])
                    candidates=self.registry.resolve(task,manifests)
                    if len(candidates)!=1:raise PipelineError('AMBIGUOUS_MODEL','Multiple approved versions match; operator selection is required.')
                    selected=candidates[0]
                    card=self.registry.record(selected['model_id'],selected['version'])['metadata']
                    req=InferenceRequest(model_id=card['model_id'],model_version=card['version'],task=task,
                        preprocessing_version=card['preprocessing_version'],question=prompt,
                        answer_kind='free_text' if task=='change_detection' else query.answer_kind,
                        options=[] if task=='change_detection' else query.options,fusion_task=query.fusion_task,
                        prealigned=query.prealigned,encoded_order_confirmed=query.encoded_order_confirmed)
                    job=Job(operation='infer',image_ids=query.image_ids,inference=self.registry.pin(req))
                step['job']=job.model_dump(mode='json')
            except PipelineError as exc:step['error']={'code':exc.code,'message':str(exc)}
            steps.append(step)
        identity=uuid.uuid4().hex
        plan={'schema_version':'1.0','plan_id':identity,'query':query.model_dump(),'created_at':time.time(),
              'router':'explicit-task-v1' if query.task else 'deterministic-lexical-v3','input_hashes':{m.image_id:m.sha256 for m in manifests},
              'steps':steps,'status':'ready' if not error and all(s['error'] is None for s in steps) else 'blocked',
              'error':error,'limitation':'Ordered bounded tools, not general reasoning. Metadata inspection is not visual inference.'}
        with self.storage.state.transaction() as db:
            if len(self.storage.state.records(db,'plan:'))>=self.storage.operations.max_retained_jobs:raise PipelineError('PLAN_CAPACITY','Plan retention capacity reached; operator archival required.')
            assert_live_assets(self.storage,db,plan['input_hashes'])
            self.storage.state.put(db,'plan:'+identity,plan)
        return plan

    def plan_operation(self,job):
        job=Job.model_validate(job)
        if job.operation not in SPECTRAL | {'inspect','statistics','align','reproject'}:
            raise PipelineError('UNSUPPORTED_OPERATION','Explicit raster operations only; inference uses the reviewed query plan.')
        manifests=[self.image(i)[0] for i in job.image_ids]
        if job.operation in SPECTRAL:
            from backend.app.geospatial.indices import validate_inputs
            validate_inputs([m.file_metadata for m in manifests],job.operation)
        if job.operation=='reproject':
            from backend.app.geospatial.reprojection import validate_grid
            validate_grid(job.grid,self.storage.budgets.warp)
        identity=uuid.uuid4().hex
        plan={'schema_version':'1.0','plan_id':identity,'query':None,'created_at':time.time(),
            'router':'explicit-raster-v1','input_hashes':{m.image_id:m.sha256 for m in manifests},
            'steps':[{'index':0,'task':job.operation,'depends_on':[],'job':job.model_dump(mode='json'),'error':None}],
            'status':'ready','error':None,'limitation':'Explicit raster processing, not learned interpretation. Scientific validation is repeated by the worker.'}
        with self.storage.state.transaction() as db:
            if len(self.storage.state.records(db,'plan:'))>=self.storage.operations.max_retained_jobs:raise PipelineError('PLAN_CAPACITY','Plan capacity reached.')
            assert_live_assets(self.storage,db,plan['input_hashes'])
            self.storage.state.put(db,'plan:'+identity,plan)
        return plan

    def record(self,kind,identity):
        if not re.fullmatch('[0-9a-f]{32}',identity):raise PipelineError('NOT_FOUND','Record not found.')
        with self.storage.state.transaction(read_only=True) as db:
            if not db.execute('SELECT 1 FROM records WHERE name=?',(kind+':'+identity,)).fetchone():raise PipelineError('NOT_FOUND','Record not found.')
            return self.storage.state.get(db,kind+':'+identity)

    def submit(self,plan_id):
        with FileLock(self.storage.root,'plan-'+plan_id).held(self.storage.operations.lock_timeout_seconds):
            plan=self.record('plan',plan_id)
            if plan['status']!='ready':raise PipelineError('PLAN_BLOCKED','Resolve plan errors before execution.')
            if plan.get('analysis_id'):return self.record('analysis',plan['analysis_id'])
            for identity,sha in plan['input_hashes'].items():
                if self.image(identity)[0].sha256!=sha:raise PipelineError('INPUT_INTEGRITY','Planned input changed.')
            identity=uuid.uuid4().hex
            # Job IDs are persisted before execution. A crash while creating this list
            # can leave inert queued jobs; no unsaved workflow is auto-executed.
            jobs=[self.executor.lifecycle.submit(s['job']) for s in plan['steps']]
            analysis={'analysis_id':identity,'plan_id':plan_id,'jobs':jobs,'created_at':time.time()}
            plan['analysis_id']=identity
            with self.storage.state.transaction() as db:
                self.storage.state.put(db,'analysis:'+identity,analysis)
                self.storage.state.put(db,'plan:'+plan_id,plan)
            return analysis

    def run(self,identity):
        analysis=self.record('analysis',identity)
        with FileLock(self.storage.root,'analysis-'+identity).held(self.storage.operations.lock_timeout_seconds):
            for job_id in analysis['jobs']:
                job=self.executor.lifecycle.get(job_id)
                if job.lifecycle in ('failed','cancelled','interrupted'):break
                if job.lifecycle=='queued':self.executor.lifecycle.run(job_id)
                if self.executor.lifecycle.get(job_id).lifecycle!='completed':break
        return self.trace(identity)

    def trace(self,identity):
        analysis=self.record('analysis',identity)
        plan=self.record('plan',analysis['plan_id'])
        steps=[]
        for job_id in analysis['jobs']:
            state=self.executor.lifecycle.get(job_id)
            result=self.executor.lifecycle._result(state).model_dump(mode='json') if state.outcome and state.lifecycle in ('completed','failed','cancelled') else None
            steps.append({'job':state.model_dump(mode='json'),'result':result})
        return {**analysis,'plan':plan,'steps':steps,'scientific_accuracy_verified':False,
                'assessments':[assessment(step['result']) for step in steps]}

    def cancel(self,identity):
        analysis=self.record('analysis',identity)
        cancelled=[];requests=[]
        for job_id in analysis['jobs']:
            state=self.executor.lifecycle.get(job_id)
            if state.lifecycle in ('queued','interrupted','active'):
                result=self.executor.lifecycle.request_cancel(job_id);requests.append(result)
                if result['state']=='cancelled':cancelled.append(job_id)
        return {'cancelled':cancelled,'requests':requests,'limitation':'Request acceptance is not termination acknowledgement. Poll trace; completion may win a race. Parent loss falls back to worker deadline/recovery.'}

    def retry(self,identity):
        analysis=self.record('analysis',identity)
        with FileLock(self.storage.root,'analysis-'+identity).held(self.storage.operations.lock_timeout_seconds):
            for job_id in analysis['jobs']:
                state=self.executor.lifecycle.get(job_id)
                if state.lifecycle in ('failed','interrupted'):
                    self.executor.lifecycle.retry(job_id)
                    return self.trace(identity)
        raise PipelineError('INVALID_TRANSITION','No failed/interrupted step eligible for retry; cancelled workflows require a new plan.')
