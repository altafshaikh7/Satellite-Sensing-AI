"""Private SAR-V1. Only the pinned local data inventory can enter this adapter."""
import hashlib
import json
import os
import time

import numpy as np
from PIL import Image

from backend.app.pipeline.files import PipelineError, safe_path
from backend.app.schemas.models import RawPrediction

MODEL = 'satquery-sar-v1'
REVISION = '753c1752602b5e739af7a7fa6947a635051897a3'
MANIFEST = '00b4dc353b6be3636992b97b6790f20c546ca9fa894080f190f2fe22848e6cdb'
FILES = ('base_model/model.safetensors','base_model/config.json','base_model/generation_config.json',
         'adapter/adapter_model.safetensors','adapter/adapter_config.json',
         'processor/processor_config.json','processor/tokenizer_config.json','processor/tokenizer.json',
         'processor/chat_template.jinja','preprocessing/normalization_config.json')


def inventory(folder):
    path=safe_path(folder/'file_integrity_manifest.json')
    contents=path.read_bytes() if path.stat().st_size<=1024**2 else b''
    if hashlib.sha256(contents).hexdigest()!=MANIFEST:
        raise PipelineError('MODEL_INTEGRITY','Unexpected SAR release manifest.')
    return json.loads(contents)


def verify(card, folder):
    from .registry import inspect_artifacts
    if (card.model_id!=MODEL or card.tasks!=['sar_interpretation'] or card.adapter_id!='sar_lora_v1'
            or card.provenance.base_model_revision!=REVISION or card.preprocessing_version!='1.0.0'):
        raise PipelineError('MODEL_IDENTITY','Unexpected SAR-V1 model contract.')
    entries=inventory(folder)
    expected={n.replace('.jinja','.txt'):entries[n]['sha256'] for n in FILES}
    expected['file_integrity_manifest.json']=MANIFEST
    if expected!={f.path:f.sha256 for f in card.files} or {
            p.relative_to(folder).as_posix() for p in folder.rglob('*') if safe_path(p).is_file()}!=set(expected):
        raise PipelineError('MODEL_INTEGRITY','SAR base, adapter or processor inventory mismatch.')
    inspect_artifacts(card,folder)


def prepare_sar(manifest):
    m=manifest.file_metadata
    tags={k.upper():v.strip().upper() for k,v in m.tags.items()}
    if m.modality!='sar' or tags.get('PLATFORM') not in ('SENTINEL-1','SENTINEL-1A','SENTINEL-1B'):
        raise PipelineError('MODALITY_MISMATCH','SAR-V1 requires a Sentinel-1 SAR patch.')
    if tags.get('PRODUCT') not in ('EUROSAT-SAR','S1_GRD_LC') or tags.get('RADIOMETRIC_UNIT')!='DB':
        raise PipelineError('SAR_REPRESENTATION','Expected EuroSAT-SAR or S1_GRD_LC calibrated dB samples.')
    if (m.width,m.height,m.count)!=(64,64,2):
        raise PipelineError('INPUT_DIMENSIONS','SAR-V1 requires exactly two 64 by 64 bands.')
    for b,pol in zip(m.bands,['VV','VH'],strict=True):
        names=[v.upper() for v in (b.description,b.tags.get('POLARIZATION'),b.tags.get('BAND_NAME')) if v]
        if not names or set(names)!={pol}:
            raise PipelineError('SAR_POLARIZATION','Explicit VV then VH band identities required.')
        if b.dtype!='float32' or b.scale!=1 or b.offset!=0 or (b.unit and b.unit.lower()!='db'):
            raise PipelineError('SAR_REPRESENTATION','Expected unscaled float32 calibrated dB.')
    return dict(image_id=manifest.image_id,sha256=manifest.sha256,role='image',modality='sar',
        sensor=tags['PLATFORM'],product=tags['PRODUCT'],acquisition_date=m.acquisition_date,
        width=64,height=64,transform=list(m.transform) if m.georeferenced else None,
        crs=m.crs if m.georeferenced else None,bands=['VV','VH'],band_indices=[1,2],
        sar_representation='db',nodata_policy='reject',resize_applied=False,
        scaling=dict(scale=[1,1],offset=[0,0],mean=[0,0],std=[1,1]),
        normalization='sar_preprocessing_v1: VV, VH, VV-VH with floor replacement and fixed training percentiles',
        warnings=['Source tags are file assertions. Calibration and sensor identity require independent confirmation.',
                  'Research model trained on template questions. Free-form answers and geographic claims are unverified.'])


def composite(values, config):
    if values.shape!=(2,64,64) or values.dtype!=np.float32 or not np.isfinite(values).all():
        raise PipelineError('PREPROCESSING_VALUES','Expected finite float32 VV and VH patches.')
    vv,vh=values
    floor=np.isclose(values,config['floor_db'],atol=1e-4,rtol=0).any(0)
    with np.errstate(over='ignore'):
        diff=np.where(floor,config['median'][2],vv-vh)
        channels=np.stack([vv,vh,diff],axis=-1).astype(np.float32)
    if not np.isfinite(channels).all():
        raise PipelineError('PREPROCESSING_VALUES','SAR channel difference overflow.')
    low,high=(np.asarray(config[k],dtype=np.float32) for k in ('low','high'))
    if np.any(high<=low):
        raise PipelineError('MODEL_FORMAT','Invalid SAR normalization ranges.')
    return np.rint(np.clip((channels-low)/(high-low),0,1)*255).astype(np.uint8)


class SARAdapter:
    def load(self,card,directory):
        verify(card,directory)
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor
        from peft import PeftModel, get_peft_model_state_dict
        from safetensors.torch import load_file
        torch.set_num_threads(min(torch.get_num_threads(),4))
        device=os.environ.get('SATQUERY_DEVICE','cpu')
        self.dtype=torch.float16 if device=='cuda' else torch.float32
        self.config=json.loads((directory/'preprocessing/normalization_config.json').read_bytes())
        self.processor=AutoProcessor.from_pretrained(directory/'processor',local_files_only=True,trust_remote_code=False)
        self.processor.chat_template=(directory/'processor/chat_template.txt').read_text(encoding='utf-8')
        self.processor.tokenizer.padding_side='left'
        base=AutoModelForImageTextToText.from_pretrained(directory/'base_model',local_files_only=True,
            trust_remote_code=False,use_safetensors=True,attn_implementation='eager',dtype=self.dtype)
        if base.config.model_type!='idefics3' or sum(p.numel() for p in base.parameters())!=507482304:
            raise PipelineError('MODEL_ARCHITECTURE','Unexpected SAR base architecture.')
        self.model=PeftModel.from_pretrained(base,str(directory/'adapter'),is_trainable=False,
            autocast_adapter_dtype=True,local_files_only=True).eval()
        saved=load_file(str(directory/'adapter/adapter_model.safetensors'))
        live=get_peft_model_state_dict(self.model,adapter_name='default',save_embedding_layers=False)
        if len(saved)!=274 or saved.keys()!=live.keys() or any(
                not torch.isfinite(v).all() or not torch.equal(v,live[k].detach().cpu()) for k,v in saved.items()):
            raise PipelineError('MODEL_INTEGRITY','SAR LoRA tensor parity failed.')
        self.environment=dict(checkpoint='checkpoint_00702',base_revision=REVISION,device=device,
            dtype=str(self.dtype),adapter_tensors='274',generation_max_new_tokens='48')

    def infer(self,request,inputs):
        import torch
        if request.model_id!=MODEL or request.task!='sar_interpretation' or len(inputs)!=1 or not request.question:
            raise PipelineError('UNSUPPORTED_TASK','SAR-V1 requires one SAR patch and a question.')
        item=inputs[0]
        if not item.valid_mask.all():
            raise PipelineError('INPUT_NODATA','SAR-V1 requires a completely valid patch.')
        rgb=composite(item.values,self.config)
        messages=[{'role':'user','content':[{'type':'image'},{'type':'text','text':request.question}]}]
        prompt=self.processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
        batch=self.processor(text=prompt,images=[Image.fromarray(rgb)],return_tensors='pt')
        width=batch['input_ids'].shape[1]
        if width>512 or batch['pixel_values'].shape!=(1,1,3,512,512) or int((batch['input_ids']==49190).sum())!=64:
            raise PipelineError('MODEL_INPUT','SAR processor requires one image and a short question.')
        device=self.environment['device']
        batch={k:v.to(device,dtype=self.dtype) if v.is_floating_point() else v.to(device) for k,v in batch.items()}
        start=time.perf_counter()
        with torch.inference_mode():
            result=self.model.generate(**batch,max_new_tokens=48,do_sample=False,use_cache=True,
                pad_token_id=self.processor.tokenizer.pad_token_id,return_dict_in_generate=True,output_logits=True)
        if not result.logits or any(not torch.isfinite(x).all() for x in result.logits):
            raise PipelineError('MODEL_OUTPUT_INVALID','Nonfinite SAR generation.')
        answer=self.processor.batch_decode(result.sequences[:,width:],skip_special_tokens=True)[0].strip()
        if not answer:
            raise PipelineError('MODEL_OUTPUT_INVALID','Empty SAR generation.')
        self.environment.update(generation_seconds=str(time.perf_counter()-start),image_tokens='64',
            composite_sha256=hashlib.sha256(rgb.tobytes()).hexdigest())
        return RawPrediction(task=request.task,answer=answer,evidence_image_ids=[item.recipe['image_id']])

    def close(self):
        self.model=None
        self.processor=None
