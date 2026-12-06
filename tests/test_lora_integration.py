"""Synthetic security/contract tests. Real model evidence lives in explicit smoke reports."""
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import rasterio
from rasterio.enums import ColorInterp
from rasterio.transform import from_origin

from backend.app.ai.lora import IDENTITIES, RESOURCE_HASHES, messages_for, audit_checkpoint, SmolVLMLoraAdapter
from backend.app.ai.optical import rgb_mapping, recipe_for, read_optical
from backend.app.ai.preprocessing import prepare_inputs
from backend.app.ai.registry import availability
from backend.app.ai.runtime import adapter_catalog
from backend.app.geospatial.validation import inspect_raster
from backend.app.pipeline.files import PipelineError
from backend.app.schemas.models import InferenceRequest
from backend.app.schemas.raster import Limits
from backend.app.service import Query
from test_models import card, approval, make_input
from test_application import application, raster_bytes, upload


def request(task='vqa',**updates):
    return InferenceRequest.model_validate(dict(model_id='satquery_optical_v4' if task=='vqa' else 'satquery_cdvqa_v1',
        model_version='1.0.0',task=task,preprocessing_version='1.0.0',question='What changed?',**updates))


def test_exact_distinct_identity_and_reversed_outer_folders():
    optical,cdvqa=IDENTITIES.values()
    assert optical[2]!=cdvqa[2]
    assert optical[3].startswith('cdvqa_v1/') and optical[1]=='checkpoint_04437'
    assert cdvqa[3].startswith('optical_v4/') and cdvqa[1]=='checkpoint_16492'


def test_optical_prompt_preserves_question():
    req=request();m=messages_for(req,1)
    assert m==[{'role':'user','content':[{'type':'image'},{'type':'text','text':req.question}]}]


def test_temporal_prompt_matches_notebook_exactly():
    m=messages_for(request('change_vqa'),2)[0]['content']
    assert m[0]['text']=='BEFORE image (earlier):' and m[1]=={'type':'image'}
    assert m[2]['text']=='AFTER image (later):' and m[3]=={'type':'image'}
    assert m[4]['text']=='Compare the two satellite images carefully. Answer the change-detection question briefly and precisely. Question: What changed?'


@pytest.mark.parametrize('task,count',[('vqa',2),('change_vqa',1),('change_vqa',0)])
def test_image_count_rejected(task,count):
    with pytest.raises(PipelineError,match='ordered before/after'):messages_for(request(task),count)


@pytest.mark.parametrize('kind',['binary','mcq'])
def test_no_prompt_rewriting_or_answer_coercion(kind):
    req=request(answer_kind=kind,options=['yes','no'] if kind=='mcq' else [])
    with pytest.raises(PipelineError,match='raw free-text'):messages_for(req,1)


def test_missing_checkpoint(tmp_path):
    with pytest.raises(PipelineError) as exc:audit_checkpoint(tmp_path,'satquery_optical_v4')
    assert exc.value.code=='MODEL_UNAVAILABLE'


def test_unknown_checkpoint(tmp_path):
    with pytest.raises(PipelineError) as exc:audit_checkpoint(tmp_path,'other')
    assert exc.value.code=='MODEL_IDENTITY'


def test_foreign_weights_rejected(tmp_path):
    for name in ['adapter_model.safetensors','adapter_config.json','processor_config.json','tokenizer.json','tokenizer_config.json','chat_template.jinja','progress.json']:
        (tmp_path/name).write_text('synthetic tampered resource')
    with pytest.raises(PipelineError) as exc:audit_checkpoint(tmp_path,'satquery_optical_v4')
    assert exc.value.code=='MODEL_IDENTITY'


@pytest.mark.parametrize('field,value',[('model_id','other'),('tasks',['change_vqa']),('tasks',['vqa','caption'])])
def test_adapter_refuses_wrong_card_before_loading(card,tmp_path,field,value):
    c=card.model_copy(update={'model_id':'satquery_optical_v4','tasks':['vqa'],field:value})
    with pytest.raises(PipelineError) as exc:SmolVLMLoraAdapter().load(c,tmp_path)
    assert exc.value.code=='MODEL_IDENTITY'


def test_runtime_stays_gated_and_requires_peft(card,approval):
    assert 'smolvlm_lora_cpu_v1' not in adapter_catalog(approval)
    approved=approval.model_copy(update={'adapter_runtime_verified':True})
    assert adapter_catalog(approved)['smolvlm_lora_cpu_v1'] is SmolVLMLoraAdapter
    c=card.model_copy(update={'adapter_id':'smolvlm_lora_cpu_v1'})
    assert any('peft' in r for r in availability(c,approved,catalog=adapter_catalog(approved)))


def metadata(tmp_path, *, names=('red','green','blue'), dtype='uint8', modality='optical', color=False, nodata=None, width=8, height=4, tags=None):
    path=tmp_path/'fixture.tif'
    with rasterio.open(path,'w',driver='GTiff',width=width,height=height,count=len(names),dtype=dtype,
            transform=from_origin(500000,2000000,10,10),crs='EPSG:32643',nodata=nodata) as out:
        out.write((np.arange(len(names)*width*height).reshape(len(names),height,width)%200).astype(dtype))
        for i,n in enumerate(names,1):
            if n:out.set_band_description(i,n)
        if modality:out.update_tags(MODALITY=modality)
        if tags:out.update_tags(**tags)
        out.colorinterp=(ColorInterp.red,ColorInterp.green,ColorInterp.blue) if color else tuple(ColorInterp.undefined for _ in names)
    return path,inspect_raster(path).metadata


@pytest.mark.parametrize('names,indices',[(('red','green','blue'),[1,2,3]),(('blue','nir','red','green'),[3,4,1])])
def test_explicit_mapping(tmp_path,names,indices):
    _,m=metadata(tmp_path,names=names)
    assert rgb_mapping(m)[0]==indices


def test_conventional_rgb_color_tags_without_modality(tmp_path):
    _,m=metadata(tmp_path,names=('','',''),modality=None,color=True)
    assert rgb_mapping(m)==([1,2,3],'color_interpretation')


@pytest.mark.parametrize('names',[('x','y','z'),('red','red','blue'),('B04','B03','B02')])
def test_ambiguous_metadata_refused(tmp_path,names):
    _,m=metadata(tmp_path,names=names)
    with pytest.raises(PipelineError):rgb_mapping(m)


def test_sentinel_mapping_is_image_index_not_sensor_number(tmp_path):
    _,m=metadata(tmp_path,names=('B08','B02','B03','B04'),modality='multispectral',tags={'PLATFORM':'Sentinel-2'})
    assert rgb_mapping(m)==([4,3,2],'sentinel2_named_bands')


def test_sar_even_with_rgb_names_is_rejected(tmp_path):
    _,m=metadata(tmp_path,modality='sar')
    with pytest.raises(PipelineError) as exc:rgb_mapping(m)
    assert exc.value.code=='MODALITY_MISMATCH'


def test_radar_metadata_rejected_without_modality_tag(tmp_path):
    _,m=metadata(tmp_path,names=('VV','VH','HH'),modality=None,color=True)
    with pytest.raises(PipelineError):rgb_mapping(m)


def test_conflicting_rgb_metadata_rejected(tmp_path):
    _,m=metadata(tmp_path,names=('blue','green','red'),color=True)
    with pytest.raises(PipelineError,match='conflict'):rgb_mapping(m)


@pytest.mark.parametrize('dtype',['uint8','uint16','float32'])
def test_bounded_preparation_no_recipe_mutation(tmp_path,dtype):
    path,m=metadata(tmp_path,dtype=dtype,width=1024,height=256)
    r=recipe_for(SimpleNamespace(file_metadata=m,image_id='1'*32,sha256='a'*64),'image')
    snapshot=json.dumps(r,sort_keys=True)
    a=read_optical(path,r,limits=Limits())
    assert a.values.shape==(3,128,512) and np.isfinite(a.values).all()
    assert 0<=a.values.min()<=a.values.max()<=1
    assert json.dumps(r,sort_keys=True)==snapshot
    if dtype!='uint8':assert len(a.recipe['display_percentiles'])==3


def test_nodata_refused(tmp_path):
    path,m=metadata(tmp_path,nodata=0)
    r=recipe_for(SimpleNamespace(file_metadata=m,image_id='1'*32,sha256='a'*64),'image')
    with pytest.raises(PipelineError) as exc:read_optical(path,r,limits=Limits())
    assert exc.value.code=='INPUT_NODATA'


def test_preview_preserves_rgb_channels(tmp_path):
    import base64,io
    from PIL import Image
    from backend.app.geospatial.preview import preview
    path,m=metadata(tmp_path)
    result=preview(path,Limits(),None)
    pixels=np.asarray(Image.open(io.BytesIO(base64.b64decode(result['png_base64']))))
    assert result['bands']==[1,2,3] and result['band'] is None
    assert pixels[0,0,:3].tolist()==[0,32,64]
    assert 'Metadata-mapped RGB' in result['meaning']


def test_ambiguous_preview_is_labelled_first_band(tmp_path):
    from backend.app.geospatial.preview import preview
    path,_=metadata(tmp_path,names=('x','y','z'))
    result=preview(path,Limits(),None)
    assert result['band']==1 and 'First-band' in result['meaning']


@pytest.mark.parametrize('change',['same_date','misaligned','reverse','missing_crs'])
def test_pair_gate_not_weakened(card,make_input,change):
    _,a=make_input();_,b=make_input(day='2025-02-01',offset=1 if change=='misaligned' else 0,
                                  crs=None if change=='missing_crs' else 'EPSG:32643')
    if change=='same_date':b.file_metadata.acquisition_date=a.file_metadata.acquisition_date
    if change=='reverse':a,b=b,a
    c=card.model_copy(update={'adapter_id':'smolvlm_lora_cpu_v1','tasks':['change_vqa'],
        'inputs':[card.inputs[0].model_copy(update={'role':'before'}),card.inputs[0].model_copy(update={'role':'after'})]})
    with pytest.raises(PipelineError) as exc:prepare_inputs(c,[a,b])
    assert exc.value.code=='PAIR_INCOMPATIBLE'


def test_explicit_optical_query_routes_describe_without_caption(application,raster_bytes):
    app,client,headers=application
    identity=upload(client,headers[0],raster_bytes)
    for question in ['Describe the land cover.','Can you identify vegetation?']:
        plan=client.post('/api/plans',headers=headers[0],json={'question':question,'image_ids':[identity],'task':'vqa'}).json()
        assert plan['router']=='explicit-task-v1' and plan['steps'][0]['task']=='vqa'
        assert plan['status']=='blocked' and plan['steps'][0]['error']['code']=='MODEL_UNAVAILABLE'
    assert len(app.state.service_for('alice').assets())==1


def test_request_cannot_name_arbitrary_task_or_runtime():
    with pytest.raises(ValueError):Query(question='test',image_ids=['1'*32],task='execute')
    with pytest.raises(ValueError):Query(question='test',image_ids=['1'*32],model_path='untrusted')
