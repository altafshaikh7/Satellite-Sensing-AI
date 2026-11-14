"""Offline merged SmolVLM adapter. Execution requires separate runtime approval."""
import json
import numpy as np
from backend.app.pipeline.files import PipelineError,safe_path
from backend.app.schemas.models import RawPrediction


def optical_pixels(prepared):
    values=prepared.values
    if values.ndim!=3 or values.shape[0]!=3 or not prepared.valid_mask.all():
        raise PipelineError('OPTICAL_INPUT','Optical adapter requires three completely valid channels.')
    if not np.isfinite(values).all() or values.min()<0 or values.max()>1:
        raise PipelineError('OPTICAL_RANGE','Prepared RGB must be finite in [0,1]; processor applies model normalization.')
    return np.rint(np.moveaxis(values,0,-1)*255).astype('uint8')


def prompt_for(request):
    if request.task not in ('vqa','caption'):raise PipelineError('UNSUPPORTED_TASK','SmolVLM adapter supports VQA/caption only, not grounding or SAR.')
    if request.task=='caption':return 'Describe only visually observable content in this image. Do not infer location, date, season or climate.'
    text=request.question
    if request.answer_kind=='binary':text+='\nReturn exactly yes or no.'
    if request.answer_kind=='mcq':text+='\nReturn exactly one of these answer texts:\n'+'\n'.join(request.options)
    return text


def decoded_prediction(text,request,image_id):
    text=text.strip()
    if not text:raise PipelineError('MODEL_OUTPUT_INVALID','Model generated an empty answer.')
    if request.task=='caption':return RawPrediction(task='caption',visual_description=text,evidence_image_ids=[image_id])
    selected=None
    if request.answer_kind=='binary':
        text=text.lower()
        if text not in ('yes','no'):raise PipelineError('INVALID_ANSWER','Generated binary answer is not exactly yes/no.')
    if request.answer_kind=='mcq':
        if text not in request.options:raise PipelineError('INVALID_ANSWER','Generated answer does not exactly match an option.')
        selected=request.options.index(text)
    return RawPrediction(task='vqa',answer=text,selected_option=selected,evidence_image_ids=[image_id])


class SmolVLMAdapter:
    def load(self,metadata,directory):
        self.model=self.processor=None
        if metadata.runtime.device!='cpu' or set(metadata.tasks)-{'vqa','caption'} or len(metadata.inputs)!=1:
            raise PipelineError('MODEL_COMPATIBILITY','This adapter is CPU, single-image optical VQA/caption only.')
        spec=metadata.inputs[0]
        if spec.representation!='rgb' or spec.modality!='optical' or spec.bands!=['red','green','blue']:
            raise PipelineError('MODEL_COMPATIBILITY','Explicit optical red/green/blue contract required.')
        declared={f.path for f in metadata.files}
        actual=set()
        for path in directory.rglob('*'):
            safe_path(path)
            if path.is_file():actual.add(path.relative_to(directory).as_posix())
        if actual!=declared or 'config.json' not in declared or 'adapter_config.json' in declared:
            raise PipelineError('MODEL_INVENTORY','Complete merged export required; no undeclared files or automatic LoRA/base-model resolution.')
        config=json.loads((directory/'config.json').read_text(encoding='utf-8'))
        if config.get('model_type')!='idefics3' or config.get('auto_map') or config.get('quantization_config'):
            raise PipelineError('MODEL_ARCHITECTURE','Only built-in Idefics3 SmolVLM configuration is accepted.')
        if not {'torch','transformers','safetensors','Pillow'}<=set(metadata.runtime.dependencies):
            raise PipelineError('MODEL_DEPENDENCIES','Exact torch/transformers/safetensors/Pillow runtime versions required.')
        try:
            import torch
            from transformers import AutoProcessor,AutoModelForImageTextToText
        except ImportError as exc:raise PipelineError('MODEL_UNAVAILABLE','Optical runtime dependencies are not installed.') from exc
        self.torch=torch
        self.processor=AutoProcessor.from_pretrained(str(directory),local_files_only=True,trust_remote_code=False)
        self.model=AutoModelForImageTextToText.from_pretrained(str(directory),local_files_only=True,
            trust_remote_code=False,use_safetensors=True,torch_dtype=torch.float32).to('cpu').eval()

    def infer(self,request,inputs):
        if len(inputs)!=1:raise PipelineError('INPUT_COUNT','Single optical image required.')
        from PIL import Image
        pixels=optical_pixels(inputs[0]);image=Image.fromarray(pixels)
        messages=[{'role':'user','content':[{'type':'image'},{'type':'text','text':prompt_for(request)}]}]
        prompt=self.processor.apply_chat_template(messages,add_generation_prompt=True,tokenize=False)
        batch=self.processor(text=prompt,images=[image],return_tensors='pt')
        if batch['input_ids'].shape[-1]>8192:raise PipelineError('MODEL_RESOURCE_LIMIT','Processor input exceeds token budget.')
        with self.torch.inference_mode():
            outputs=self.model.generate(**batch,max_new_tokens=128,do_sample=False,use_cache=True)
        text=self.processor.batch_decode(outputs[:,batch['input_ids'].shape[-1]:],skip_special_tokens=True)[0]
        return decoded_prediction(text,request,inputs[0].recipe['image_id'])

    def close(self):
        self.model=self.processor=None
