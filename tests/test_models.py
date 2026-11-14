"""Synthetic contract fixtures and explicitly test-only adapters; no satellite AI."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import secrets
import struct

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from pydantic import ValidationError

from backend.app.schemas.models import (ModelMetadata,ModelInput,Scaling,ModelFile,RegistrationApproval,
    InferenceRequest,RawPrediction,Confidence,Box,InferenceProvenance,ConfidenceMethod)
from backend.app.schemas.pipeline import Job,InputManifest,Budgets
from backend.app.schemas.raster import Limits
from backend.app.pipeline.files import PipelineError,canonical
from backend.app.pipeline.storage import Storage
from backend.app.pipeline.jobs import JobExecutor
from backend.app.geospatial.validation import inspect_raster
from backend.app.geospatial.sensor_adapters import adapt_sensor
from backend.app.ai.registry import ModelRegistry,inspect_artifacts
from backend.app.ai.preprocessing import prepare_inputs,read_prepared
from backend.app.ai.results import validate_prediction
from backend.app.ai.runtime import ADAPTERS,invoke_adapter,check_request


def tensor_fixture():
    header=json.dumps({'fixture':{'dtype':'F32','shape':[1],'data_offsets':[0,4]}},separators=(',',':')).encode()
    header+=b' '*((-len(header))%8)
    return struct.pack('<Q',len(header))+header+struct.pack('<f',0.0)


def spec(representation='rgb',role='image'):
    bands={'rgb':['red','green','blue'],'multispectral':['B02','B03','B04','B08'],'sar':['VV','VH']}[representation]
    return ModelInput(role=role,representation=representation,modality={'rgb':'optical','multispectral':'multispectral','sar':'sar'}[representation],
        bands=bands,band_indices=list(range(1,len(bands)+1)),max_width=8,max_height=8,
        resolution_notes='Synthetic fixture grid only; native band resolutions are not inferred.',
        color_space='sensor_rgb' if representation=='rgb' else None,
        sar_representation='linear_power' if representation=='sar' else None,
        scaling=Scaling(version='1.0.0',scale=[1]*len(bands),offset=[0]*len(bands),mean=[0]*len(bands),std=[1]*len(bands),provenance='software fixture explicit identity transform'))


@pytest.fixture
def card():
    data=tensor_fixture()
    return ModelMetadata(model_id='fixture_contract',version='1.0.0',adapter_id='fixture_not_installed',
        artifact_kind='software_test_fixture',tasks=['vqa','caption','grounding'],inputs=[spec()],preprocessing_version='1.0.0',
        output_schema='satquery.prediction.v1',files=[ModelFile(path='chosen-name.safetensors',role='weights',format='safetensors',sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))],
        provenance={'source':'software fixture','license':'test-only','license_reference':'fixture source',
            'dataset_split_reference':'no dataset; software fixture','split_manifest_sha256':'0'*64,'metrics_scope':'software_fixture'},
        runtime={'device':'cpu','memory_bytes':1024**2,'dependencies':{},'notes':'No real model or trained weights.'})


@pytest.fixture
def approval():
    return RegistrationApproval(reviewed_by='test harness',reference='software fixture review',license_reviewed=True)


@pytest.fixture
def storage(tmp_path):
    return Storage(tmp_path/'managed',manifest_key=secrets.token_bytes(32))


@pytest.fixture
def make_input(tmp_path):
    counter=0
    def make(representation='rgb',*,day='2025-01-01',crs='EPSG:32643',bands=None,tags=None,width=4,offset=0):
        nonlocal counter
        counter+=1
        contract=spec(representation)
        names=bands or contract.bands
        path=tmp_path/f'software_fixture_{counter}.tif'
        with rasterio.open(path,'w',driver='GTiff',width=width,height=4,count=len(names),dtype='uint16',
                           crs=crs,transform=from_origin(500000+offset,2000000,10,10)) as dst:
            dst.write(np.arange(len(names)*4*width,dtype='uint16').reshape(len(names),4,width))
            for i,name in enumerate(names,1):dst.set_band_description(i,name)
            dst.update_tags(**({'MODALITY':contract.modality,'ACQUISITION_DATE':day}|({'RADIOMETRIC_UNIT':'linear_power'} if representation=='sar' else {})|(tags or {})))
        validation=inspect_raster(path)
        assert validation.valid
        manifest=InputManifest(image_id=f'{counter:032x}',original_filename_untrusted=path.name,relative_path=path.name,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),file_bytes=path.stat().st_size,staged_at=datetime.now(timezone.utc),
            file_metadata=validation.metadata,sensor=adapt_sensor(validation.metadata),unknown_fields=[],
            validation=validation.model_dump(mode='json',exclude_computed_fields=True))
        return path,manifest
    return make


def provision(registry,card):
    directory=registry.directory(card.model_id,card.version)
    directory.mkdir(parents=True)
    (directory/card.files[0].path).write_bytes(tensor_fixture())
    return directory


def request(card,**changes):
    value={'model_id':card.model_id,'model_version':card.version,'task':'vqa','preprocessing_version':card.preprocessing_version,
           'question':'Software test query','expected_model_digest':hashlib.sha256(canonical(card)).hexdigest()}
    return InferenceRequest.model_validate(value|changes)


def provenance(card,prepared,req):
    stamp=datetime.now(timezone.utc)
    return InferenceProvenance(model_id=card.model_id,model_version=card.version,model_digest=req.expected_model_digest,
        model_artifact_hashes={f.path:f.sha256 for f in card.files},preprocessing_version=card.preprocessing_version,
        preprocessing=prepared,input_hashes={p['image_id']:p['sha256'] for p in prepared},started_at=stamp,completed_at=stamp,
        adapter_id=card.adapter_id,execution_environment={'scope':'test-only contract validation'})


def test_registry_states_and_no_production_adapter(card,approval,storage):
    registry=ModelRegistry(storage)
    assert not registry.status(card.model_id,card.version)['registered']
    missing=registry.register(card,approval)
    assert missing['registered'] and missing['metadata_validated'] and missing['artifacts']=='unavailable' and not missing['available']
    provision(registry,card)
    ready=registry.status(card.model_id,card.version)
    assert ready['artifacts']=='validated' and not ready['available'] and len(ADAPTERS)==0
    assert any('test artifacts' in reason for reason in ready['reasons'])
    restarted=ModelRegistry(Storage(storage.root,manifest_key=storage.key))
    assert restarted.record(card.model_id,card.version)['digest']==hashlib.sha256(canonical(card)).hexdigest()


def test_hash_mismatch(card,approval,storage):
    registry=ModelRegistry(storage);registry.register(card,approval);directory=provision(registry,card)
    with (directory/card.files[0].path).open('ab') as stream:stream.write(b'changed')
    assert registry.status(card.model_id,card.version)['artifacts']=='invalid'


@pytest.mark.parametrize('version',['latest','main','1','../1.0.0','1.0'])
def test_invalid_model_version(card,version):
    with pytest.raises(ValidationError):ModelMetadata.model_validate(card.model_dump()|{'version':version})


@pytest.mark.parametrize('name',['../weights.safetensors','C:/weights.safetensors','/weights.safetensors','a\\weights.safetensors','a/../weights.safetensors','a.safetensors:stream'])
def test_artifact_path_traversal(card,name):
    with pytest.raises(ValidationError):ModelFile.model_validate(card.files[0].model_dump()|{'path':name})


@pytest.mark.parametrize('format,name',[('pickle','weights.pkl'),('safetensors','weights.pt'),('json','weights.json')])
def test_unsupported_model_formats(card,format,name):
    with pytest.raises(ValidationError):ModelFile.model_validate(card.files[0].model_dump()|{'format':format,'path':name})


def test_untrusted_registration_and_version_overwrite(card,approval,storage):
    registry=ModelRegistry(storage)
    with pytest.raises(PipelineError,match='review'):registry.register(card,approval.model_copy(update={'license_reviewed':False}))
    registry.register(card,approval)
    with pytest.raises(PipelineError,match='immutable'):registry.register(card,approval)


@pytest.mark.parametrize('field',['inputs','runtime','provenance','files','preprocessing_version','output_schema'])
def test_missing_model_metadata(card,field):
    value=card.model_dump();value.pop(field)
    with pytest.raises(ValidationError):ModelMetadata.model_validate(value)


def test_bad_tensor_header_not_deserialized(card,approval,storage):
    registry=ModelRegistry(storage)
    bad=b'not a pickle or a safetensor'
    altered=card.model_copy(update={'files':[card.files[0].model_copy(update={'sha256':hashlib.sha256(bad).hexdigest(),'bytes':len(bad)})]})
    registry.register(altered,approval)
    folder=registry.directory(card.model_id,card.version);folder.mkdir(parents=True);(folder/card.files[0].path).write_bytes(bad)
    assert registry.status(card.model_id,card.version)['artifacts']=='invalid'


def test_wrong_channels_and_band_order(card,make_input):
    _,m=make_input(bands=['red','green'])
    with pytest.raises(PipelineError,match='channel'):prepare_inputs(card,[m])
    _,m=make_input(bands=['blue','green','red'])
    with pytest.raises(PipelineError,match='bands/order'):prepare_inputs(card,[m])


def test_rgb_multispectral_confusion_and_explicit_mapping(card,make_input):
    _,m=make_input('multispectral')
    with pytest.raises(PipelineError,match='modality'):prepare_inputs(card,[m])
    path,m=make_input(bands=['blue','green','red'])
    mapped=card.model_copy(update={'inputs':[spec().model_copy(update={'band_indices':[3,2,1]})]})
    recipe=prepare_inputs(mapped,[m])[0]
    array=read_prepared(path,recipe)
    assert recipe['band_indices']==[3,2,1] and array.values[0,0,0]==32


@pytest.mark.parametrize('representation',['rgb','multispectral','sar'])
def test_real_preparation_contracts(card,make_input,representation):
    path,m=make_input(representation)
    adapted=card.model_copy(update={'inputs':[spec(representation)]})
    recipe=prepare_inputs(adapted,[m])[0]
    data=read_prepared(path,recipe)
    assert data.values.shape==(len(spec(representation).bands),4,4)
    assert data.valid_mask.all() and not recipe['resize_applied'] and not recipe['resampling_applied']
    assert data.values.dtype==np.float32


def test_sar_missing_polarization_and_units(card,make_input):
    sar=card.model_copy(update={'inputs':[spec('sar')]})
    _,m=make_input('sar',bands=['VV','unknown'])
    with pytest.raises(PipelineError):prepare_inputs(sar,[m])
    _,m=make_input('sar',tags={'RADIOMETRIC_UNIT':'db'})
    with pytest.raises(PipelineError,match='amplitude/power/dB'):prepare_inputs(sar,[m])


def test_dimensions_crs_and_malformed_geometry(card,make_input):
    _,m=make_input(width=9)
    with pytest.raises(PipelineError,match='dimensions'):prepare_inputs(card,[m])
    _,m=make_input(crs=None)
    assert prepare_inputs(card,[m])[0]['crs'] is None
    required=card.model_copy(update={'inputs':[spec().model_copy(update={'require_crs':True})]})
    with pytest.raises(PipelineError,match='georeferencing'):prepare_inputs(required,[m])
    m.file_metadata.transform=(0,0,0,0,0,0)
    with pytest.raises(PipelineError,match='affine'):prepare_inputs(card,[m])


def test_scaling_math_and_memory_budget(card,make_input):
    path,m=make_input()
    scale=spec().scaling.model_copy(update={'scale':[2,2,2],'offset':[1,1,1],'mean':[3,3,3],'std':[2,2,2]})
    altered=card.model_copy(update={'inputs':[spec().model_copy(update={'scaling':scale})]})
    recipe=prepare_inputs(altered,[m])[0]
    data=read_prepared(path,recipe)
    np.testing.assert_array_equal(data.values,np.arange(48,dtype='float32').reshape(3,4,4)-1)
    with pytest.raises(PipelineError,match='memory budget'):read_prepared(path,recipe,limits=Limits(max_read_bytes=1))


def temporal(card):
    return ModelMetadata.model_validate(card.model_dump()|{'tasks':['change_vqa','change_detection'],
        'inputs':[spec(role='before').model_dump(),spec(role='after').model_dump()],'change_classes':[0,1]})


def test_temporal_pair_order_missing_date_and_alignment(card,make_input):
    card=temporal(card);_,a=make_input();_,b=make_input(day='2025-02-01')
    assert [p['role'] for p in prepare_inputs(card,[a,b])]==['before','after']
    with pytest.raises(PipelineError,match='layout'):prepare_inputs(card,[a])
    with pytest.raises(PipelineError,match='Pair'):prepare_inputs(card,[b,a])
    _,shift=make_input(day='2025-02-01',offset=10)
    with pytest.raises(PipelineError,match='aligned'):prepare_inputs(card,[a,shift])
    b.file_metadata.acquisition_date=None
    with pytest.raises(PipelineError):prepare_inputs(card,[a,b])


def test_joint_pair_requires_both_modalities(card,make_input):
    paired=ModelMetadata.model_validate(card.model_dump()|{'tasks':['optical_sar'],
        'inputs':[spec(role='optical').model_dump(),spec('sar',role='sar').model_dump()]})
    _,a=make_input();_,b=make_input('sar')
    assert len(prepare_inputs(paired,[a,b]))==2
    with pytest.raises(PipelineError):prepare_inputs(paired,[a,a])


def test_capability_candidates_and_explicit_version(card,approval,storage,make_input):
    registry=ModelRegistry(storage);registry.register(card,approval)
    other=card.model_copy(update={'model_id':'sar_fixture','tasks':['sar_interpretation'],'inputs':[spec('sar')]})
    registry.register(other,approval)
    _,m=make_input()
    results=registry.candidates('vqa',[m])
    assert sum(r['compatible'] for r in results)==1 and not any(r['status']['available'] for r in results)
    with pytest.raises(PipelineError,match='task'):check_request(request(card,task='change_vqa'),card,hashlib.sha256(canonical(card)).hexdigest())
    with pytest.raises(PipelineError,match='digest'):registry.pin(request(card,expected_model_digest='0'*64))


def test_inference_job_schema_rejects_wrong_count_and_missing_question(card):
    with pytest.raises(ValidationError):InferenceRequest.model_validate(request(card).model_dump()|{'question':None})
    with pytest.raises(ValidationError):Job(operation='infer',image_ids=['1'*32])
    with pytest.raises(ValidationError):Job(operation='infer',image_ids=['1'*32],inference=request(card,task='change_vqa'))
    with pytest.raises(ValidationError):Job(operation='inspect',image_ids=['1'*32],inference=request(card))


def test_real_unavailable_inference_durable_retry_cancel_and_integrity(card,storage,make_input):
    path,_=make_input();m=storage.stage(path);executor=JobExecutor(storage)
    job=Job(operation='infer',image_ids=[m.image_id],inference=request(card,expected_model_digest=None))
    identity=executor.lifecycle.submit(job)
    result=executor.lifecycle.run(identity)
    assert not result.success and result.prediction is None and result.error.code=='MODEL_UNAVAILABLE'
    assert result.parameters.inference.model_version=='1.0.0' and result.completed_at>=result.started_at
    assert executor.lifecycle.get(identity).lifecycle=='failed' and executor.verify(result.job_id)==result
    executor.lifecycle.retry(identity);again=executor.lifecycle.run(identity)
    assert not again.success and again.job_id!=result.job_id and len(executor.lifecycle.get(identity).attempts)==2
    cancelled=executor.lifecycle.submit(job);executor.lifecycle.cancel(cancelled)
    with pytest.raises(PipelineError):executor.lifecycle.run(cancelled)
    manifest=storage.root/'jobs'/again.job_id/'manifest.json'
    value=json.loads(manifest.read_text());value['payload']['parameters']['inference']['model_version']='9.0.0';manifest.write_text(json.dumps(value))
    with pytest.raises(PipelineError):executor.verify(again.job_id)


def test_validated_fixture_still_cannot_run_as_production_model(card,approval,storage,make_input):
    registry=ModelRegistry(storage);registry.register(card,approval);provision(registry,card)
    path,_=make_input();m=storage.stage(path)
    result=JobExecutor(storage).execute(Job(operation='infer',image_ids=[m.image_id],inference=request(card,expected_model_digest=None)))
    assert not result.success and result.error.code=='MODEL_UNAVAILABLE' and result.prediction is None
    assert result.parameters.inference.expected_model_digest==hashlib.sha256(canonical(card)).hexdigest()


def test_concurrent_unavailable_inference_preserves_admission(card,storage,make_input):
    path,_=make_input();m=storage.stage(path);executor=JobExecutor(storage)
    job=Job(operation='infer',image_ids=[m.image_id],inference=request(card,expected_model_digest=None))
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:executor.execute(job),range(2)))
    assert all(not r.success and r.error.code=='MODEL_UNAVAILABLE' for r in results)
    assert len({r.job_id for r in results})==2 and storage.runner.peak_active==1
    assert storage.state.snapshot()['reservations']==0


def test_binary_and_mcq_validation(card,approval,make_input):
    _,m=make_input();prepared=prepare_inputs(card,[m])
    req=request(card,answer_kind='mcq',options=['fixture A','fixture B'])
    raw=RawPrediction(task='vqa',answer='fixture B',selected_option=1,evidence_image_ids=[m.image_id])
    valid=validate_prediction(raw,req,card,approval,prepared,provenance(card,prepared,req))
    assert valid.prediction.confidence.kind=='unavailable'
    with pytest.raises(PipelineError,match='MCQ'):validate_prediction(raw.model_copy(update={'selected_option':0}),req,card,approval,prepared,provenance(card,prepared,req))
    binary=request(card,answer_kind='binary')
    with pytest.raises(PipelineError,match='Binary'):validate_prediction(raw.model_copy(update={'selected_option':None}),binary,card,approval,prepared,provenance(card,prepared,binary))


@pytest.mark.parametrize('coords',[(-1,0,2,2),(1,1,0,2),(0,0,0,1),(0,0,float('nan'),1)])
def test_invalid_box_geometry(coords):
    with pytest.raises(ValidationError):Box(image_id='1'*32,xyxy=coords,label='fixture region')


def test_grounding_bounds_and_actual_pixel_geometry(card,approval,make_input):
    _,m=make_input();prepared=prepare_inputs(card,[m]);req=request(card,task='grounding')
    raw=RawPrediction(task='grounding',boxes=[Box(image_id=m.image_id,xyxy=(0,0,2,2),label='fixture region')],evidence_image_ids=[m.image_id])
    result=validate_prediction(raw,req,card,approval,prepared,provenance(card,prepared,req))
    assert result.spatial_evidence[0]['polygon'][2]==(500020,1999980)
    bad=raw.model_copy(update={'boxes':[Box(image_id=m.image_id,xyxy=(0,0,5,4),label='fixture')]})
    with pytest.raises(PipelineError,match='outside'):validate_prediction(bad,req,card,approval,prepared,provenance(card,prepared,req))
    _,plain=make_input(crs=None);p=prepare_inputs(card,[plain])
    raw=raw.model_copy(update={'boxes':[Box(image_id=plain.image_id,xyxy=(0,0,1,1),label='fixture')],'evidence_image_ids':[plain.image_id]})
    result=validate_prediction(raw,req,card,approval,p,provenance(card,p,req))
    assert result.spatial_evidence[0]['polygon'] is None and result.spatial_evidence[0]['crs'] is None


def test_missing_evidence_and_provenance(card,approval,make_input):
    _,m=make_input();p=prepare_inputs(card,[m]);req=request(card)
    raw=RawPrediction(task='vqa',answer='fixture output',evidence_image_ids=['f'*32])
    with pytest.raises(PipelineError,match='evidence'):validate_prediction(raw,req,card,approval,p,provenance(card,p,req))
    raw.evidence_image_ids=[m.image_id]
    bad=provenance(card,p,req).model_copy(update={'model_version':'2.0.0'})
    with pytest.raises(PipelineError,match='identity'):validate_prediction(raw,req,card,approval,p,bad)


@pytest.mark.parametrize('kind,value',[('normalized',1.1),('calibrated',-0.1),('raw',float('inf'))])
def test_invalid_confidence(kind,value):
    with pytest.raises(ValidationError):Confidence(kind=kind,value=value,method_id='fixture',reason=None)


def test_uncalibrated_probability_rejected(card,approval,make_input):
    _,m=make_input();p=prepare_inputs(card,[m]);req=request(card)
    raw=RawPrediction(task='vqa',answer='fixture',evidence_image_ids=[m.image_id],
        confidence=Confidence(kind='calibrated',value=0.8,method_id='unreviewed',reason=None))
    with pytest.raises(PipelineError,match='confidence method'):validate_prediction(raw,req,card,approval,p,provenance(card,p,req))


def test_caption_context_separate_and_not_hallucinated(card,approval,make_input):
    _,m=make_input();p=prepare_inputs(card,[m]);req=request(card,task='caption',question=None)
    raw=RawPrediction(task='caption',visual_description='Software-test text, not a satellite prediction.',evidence_image_ids=[m.image_id])
    assert validate_prediction(raw,req,card,approval,p,provenance(card,p,req)).prediction.external_context==[]
    raw=RawPrediction.model_validate(raw.model_dump()|{'external_context':[{'image_id':m.image_id,'field':'sensor','value':'Invented sensor','source':'file_metadata'}]})
    with pytest.raises(PipelineError,match='context'):validate_prediction(raw,req,card,approval,p,provenance(card,p,req))


def test_change_result_requires_actual_verified_mask(card,approval,make_input):
    card=temporal(card);_,a=make_input();_,b=make_input(day='2025-02-01');p=prepare_inputs(card,[a,b]);req=request(card,task='change_detection',question=None)
    raw=RawPrediction(task='change_detection',evidence_image_ids=[a.image_id,b.image_id],
        change={'before_id':a.image_id,'after_id':b.image_id,'mask_artifact_id':'e'*32,'classes':[0,1]})
    with pytest.raises(PipelineError,match='verified aligned mask'):validate_prediction(raw,req,card,approval,p,provenance(card,p,req))
    raw.change.classes=[999]
    with pytest.raises(PipelineError,match='class'):validate_prediction(raw,req,card,approval,p,provenance(card,p,req))


def test_adapter_protocol_test_double_is_test_only(card,approval,make_input,tmp_path):
    path,m=make_input();p=prepare_inputs(card,[m]);req=request(card)
    class ContractTestDouble:
        """Not a model. Exists only in this unit test, never in the production catalog."""
        closed=False
        def load(self,metadata,directory):assert metadata.artifact_kind=='software_test_fixture'
        def infer(self,request,inputs):
            assert inputs[0].values.shape==(3,4,4)
            return RawPrediction(task='vqa',answer='contract-test-only',evidence_image_ids=[m.image_id])
        def close(self):self.closed=True
    adapter=ContractTestDouble()
    result=invoke_adapter(adapter,req,card,approval,[read_prepared(path,p[0])],p,req.expected_model_digest,tmp_path)
    assert adapter.closed and result.provenance.model_version=='1.0.0'
    assert not ADAPTERS and result.prediction.answer=='contract-test-only'


def test_resolver_never_selects_unavailable_model(card,approval,storage,make_input):
    registry=ModelRegistry(storage);registry.register(card,approval);provision(registry,card)
    _,manifest=make_input()
    with pytest.raises(PipelineError) as error:registry.resolve('vqa',[manifest])
    assert error.value.code=='MODEL_UNAVAILABLE'


@pytest.mark.parametrize('task',['sar_interpretation','multispectral_interpretation','change_vqa'])
def test_task_modality_layout_contract(card,task):
    with pytest.raises(ValidationError):ModelMetadata.model_validate(card.model_dump()|{'tasks':[task]})


def test_blank_question_and_prediction_rejected(card):
    with pytest.raises(ValidationError):request(card,question='   ')
    with pytest.raises(ValidationError):RawPrediction(task='vqa',answer='  ',evidence_image_ids=['1'*32])


def test_duplicate_tensor_header_rejected(card,tmp_path):
    header=b'{"x":{"dtype":"F32","shape":[1],"data_offsets":[0,4]},"x":{"dtype":"F32","shape":[1],"data_offsets":[0,4]}}'
    data=struct.pack('<Q',len(header))+header+struct.pack('<f',0)
    file=card.files[0].model_copy(update={'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
    (tmp_path/file.path).write_bytes(data)
    with pytest.raises(PipelineError) as error:inspect_artifacts(card.model_copy(update={'files':[file]}),tmp_path)
    assert error.value.code=='MODEL_FORMAT'


@pytest.mark.parametrize('setting,expected',[
    ({'requires_hard_isolation':True},'ISOLATION_REQUIRED'),
    ({'memory_bytes':2**40},'MODEL_RESOURCE_LIMIT')])
def test_worker_resource_requirements_fail_closed(card,approval,storage,make_input,setting,expected):
    card=card.model_copy(update={'runtime':card.runtime.model_copy(update=setting)})
    registry=ModelRegistry(storage);registry.register(card,approval);provision(registry,card)
    path,_=make_input();manifest=storage.stage(path)
    result=JobExecutor(storage).execute(Job(operation='infer',image_ids=[manifest.image_id],inference=request(card)))
    assert not result.success and result.prediction is None and result.error.code==expected


def test_preprocessing_version_rejected(card):
    with pytest.raises(PipelineError) as error:
        check_request(request(card,preprocessing_version='2.0.0'),card,hashlib.sha256(canonical(card)).hexdigest())
    assert error.value.code=='PREPROCESSING_VERSION'


def test_model_directory_redirection_rejected(card,approval,storage,tmp_path):
    import os
    import subprocess
    registry=ModelRegistry(storage);registry.register(card,approval)
    target=tmp_path/'external-model';target.mkdir();(target/card.files[0].path).write_bytes(tensor_fixture())
    link=registry.directory(card.model_id,card.version);link.parent.mkdir(parents=True,exist_ok=True)
    try:link.symlink_to(target,target_is_directory=True)
    except OSError:
        if os.name!='nt':raise
        env=os.environ.copy();env.update(SATQUERY_TEST_LINK=str(link),SATQUERY_TEST_TARGET=str(target))
        result=subprocess.run(['powershell','-NoProfile','-Command',
            'New-Item -ItemType Junction -Path $env:SATQUERY_TEST_LINK -Target $env:SATQUERY_TEST_TARGET'],env=env,capture_output=True,text=True)
        assert result.returncode==0,result.stderr
    try:
        with pytest.raises(PipelineError,match='reparse'):registry.directory(card.model_id,card.version)
        assert registry.status(card.model_id,card.version)['artifacts']=='invalid'
    finally:
        if link.is_symlink():link.unlink()
        else:os.rmdir(link)  # Only the fixture junction, never its target.
