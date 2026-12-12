"""Offline, identity-bound SmolVLM LoRA inference. No downloads or pickle loading."""
import gc
import hashlib
import json
import time
from pathlib import Path

from backend.app.pipeline.files import PipelineError, safe_path
from backend.app.schemas.models import RawPrediction
from .smolvlm import optical_pixels

BASE_ID = 'HuggingFaceTB/SmolVLM-256M-Instruct'
BASE_REVISION = 'd039ab0d4b9311b617e8ffec1d06c8464364aeb3'
BASE_SHA256 = '74dea5904032e5ae99a2e0eef5179e6ac0f1dedc3ab0c7c2a5d4d387c843203e'
BASE_CONFIG_SHA256 = 'b70fb4bfde88df9eeebc9d8ff523733b8bf70d6c9b06c610325960e06ae9db52'
IDENTITIES = {
    'satquery_optical_v4': ('vqa', 'checkpoint_04437',
        '757e10ceec44e5d2e0b725cf7a8fb2d59882182e318e1020e7d3d0254bb47e1f',
        'cdvqa_v1/satquery_optical_v4_stable/checkpoint_04437'),
    'satquery_cdvqa_v1': ('change_vqa', 'checkpoint_16492',
        '38f866240256638e90d9f55ff9b04c5756f2fd998640143a406e99110611d554',
        'optical_v4/satquery_cdvqa_v1/checkpoint_16492'),
}
RESOURCE_HASHES = {
    'processor_config.json':'f440cfc78d123b5c9cc3612c2c9458f38bea8619b95d3dbe116d43b3d12bbca9',
    'tokenizer.json':'2500f374cdc89040032a7d8437b6ed0fe745667b1194c17914d062ee31701605',
    'tokenizer_config.json':'e3dbc4d0735aa794532520ec36b6ab46bc075a306f18a8fa725a8aad6c39caa1',
    'chat_template.jinja':'af80b984f1e7c2dff1bb2dc3ecbf83fe385ab1cf84118b810e4bf64e73b414b8',
}
ADAPTER_CONFIG_HASHES = {
    'satquery_optical_v4':'c3068bb5ffff4debcdd19d2a1bee6474415a8ab52ddf13703ad85af61681985a',
    'satquery_cdvqa_v1':'28f9ad1742c78fef50a07d297a406da6c82c221c3119dd406ddfa78d92bb673a',
}


def validate_card(card):
    identity=IDENTITIES.get(card.model_id)
    if identity is None or card.tasks!=[identity[0]] or card.runtime.device!='cpu':
        raise PipelineError('MODEL_IDENTITY','Unsupported LoRA identity/task/device.')
    expected={'base/model.safetensors':BASE_SHA256,'base/config.json':BASE_CONFIG_SHA256,
              'adapter/adapter_model.safetensors':identity[2],
              'adapter/adapter_config.json':ADAPTER_CONFIG_HASHES[card.model_id],
              **{'adapter/'+k.replace('.jinja','.txt'):v for k,v in RESOURCE_HASHES.items()}}
    declared={f.path:f.sha256 for f in card.files}
    if any(declared.get(k)!=v for k,v in expected.items()):
        raise PipelineError('MODEL_IDENTITY','Registry hashes do not match the reviewed base, processor and exact task adapter.')


def sha256(path):
    with safe_path(Path(path)).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def audit_checkpoint(directory, model_id):
    """Read only. Hashes pin identity, not authorship or scientific accuracy."""
    if model_id not in IDENTITIES:
        raise PipelineError('MODEL_IDENTITY', 'Unknown reviewed adapter identity.')
    directory = safe_path(Path(directory).absolute())
    task, checkpoint, expected, _ = IDENTITIES[model_id]
    required = ['adapter_model.safetensors', 'adapter_config.json', 'processor_config.json',
                'tokenizer.json', 'tokenizer_config.json', 'chat_template.jinja', 'progress.json']
    for name in required:
        if not safe_path(directory/name).is_file():
            raise PipelineError('MODEL_UNAVAILABLE', 'Required checkpoint resource is missing: '+name)
    hashes = {name: sha256(directory/name) for name in required}
    if hashes['adapter_model.safetensors'] != expected:
        raise PipelineError('MODEL_IDENTITY', 'Adapter does not match the requested final checkpoint.')
    if hashes['adapter_config.json'] != ADAPTER_CONFIG_HASHES[model_id]:
        raise PipelineError('MODEL_COMPATIBILITY','Adapter configuration differs from the audited checkpoint.')
    if any(hashes[name] != value for name,value in RESOURCE_HASHES.items()):
        raise PipelineError('MODEL_PROCESSOR', 'Processor/tokenizer/template bytes differ from the audited checkpoints.')
    config = json.loads((directory/'adapter_config.json').read_text())
    if (config.get('base_model_name_or_path') != BASE_ID or config.get('peft_type') != 'LORA'
            or config.get('r') != 8 or config.get('lora_alpha') != 16
            or set(config.get('target_modules', [])) != {'q_proj', 'v_proj'}
            or config.get('modules_to_save') or config.get('use_dora')):
        raise PipelineError('MODEL_COMPATIBILITY', 'Unexpected LoRA/base architecture.')
    processor = json.loads((directory/'processor_config.json').read_text())
    image = processor.get('image_processor', {})
    if (processor.get('processor_class') != 'Idefics3Processor' or processor.get('image_seq_len') != 64
            or image.get('do_image_splitting') is not False or image.get('size') != {'longest_edge':512}
            or image.get('image_mean') != [.5]*3 or image.get('image_std') != [.5]*3):
        raise PipelineError('MODEL_PROCESSOR', 'Checkpoint processor contract differs from the reviewed configuration.')
    manifest = directory/'checkpoint_manifest.json'
    if manifest.exists():
        for name, item in json.loads(manifest.read_text())['files'].items():
            if Path(name).name != name or ':' in name or '\\' in name:
                raise PipelineError('UNSAFE_PATH', 'Invalid checkpoint manifest path.')
            path = safe_path(directory/name)
            if path.stat().st_size != item['bytes'] or sha256(path) != item['sha256']:
                raise PipelineError('MODEL_INTEGRITY', 'Checkpoint manifest mismatch: '+name)
    declared = directory/'adapter_sha256.txt'
    if declared.exists() and declared.read_text().strip() != expected:
        raise PipelineError('MODEL_INTEGRITY', 'Declared adapter digest mismatch.')
    progress = json.loads((directory/'progress.json').read_text())
    if progress.get('updates') != int(checkpoint.split('_')[1]):
        raise PipelineError('MODEL_IDENTITY', 'Checkpoint progress does not match final step.')
    return {'model_id':model_id, 'task':task, 'checkpoint':checkpoint, 'hashes':hashes,
            'manifest_verified':manifest.exists(), 'base_training_revision':config.get('revision'),
            'processor':processor, 'progress':progress,
            'limitations':['Original training base revision is not recorded by the notebooks or adapter files.',
                          'Hash verification does not reproduce training or independent evaluation.']}


def messages_for(request, count):
    expected = 2 if request.task == 'change_vqa' else 1
    if request.task not in ('vqa', 'change_vqa') or count != expected:
        raise PipelineError('INPUT_COUNT', 'Optical VQA needs one image; CDVQA needs ordered before/after images.')
    if request.answer_kind != 'free_text':
        raise PipelineError('ANSWER_FORMAT', 'These checkpoints currently expose raw free-text generation only.')
    if request.task == 'change_vqa':
        return [{'role':'user','content':[
            {'type':'text','text':'BEFORE image (earlier):'}, {'type':'image'},
            {'type':'text','text':'AFTER image (later):'}, {'type':'image'},
            {'type':'text','text':'Compare the two satellite images carefully. '
             'Answer the change-detection question briefly and precisely. '
             f'Question: {request.question}'}]}]
    return [{'role':'user', 'content':[{'type':'image'} for _ in range(count)] +
             [{'type':'text', 'text':request.question}]}]


class SmolVLMLoraAdapter:
    """One adapter per killable job; never switch adapters on a shared live model."""
    def load(self, metadata, directory):
        self.model = self.processor = None
        self.environment = {}
        identity = IDENTITIES.get(metadata.model_id)
        if (identity is None or metadata.tasks != [identity[0]] or metadata.runtime.device != 'cpu'
                or len(metadata.inputs) != (2 if identity[0]=='change_vqa' else 1)):
            raise PipelineError('MODEL_IDENTITY', 'Model/task/device does not match the fixed adapter identity.')
        validate_card(metadata)
        directory = safe_path(Path(directory))
        declared = {f.path for f in metadata.files}
        actual = {p.relative_to(directory).as_posix() for p in directory.rglob('*') if safe_path(p).is_file()}
        if declared != actual:
            raise PipelineError('MODEL_INVENTORY', 'Runtime requires the exact curated data-only inventory.')
        if sha256(directory/'adapter/adapter_model.safetensors') != identity[2] or sha256(directory/'base/model.safetensors') != BASE_SHA256:
            raise PipelineError('MODEL_IDENTITY', 'Exact base and adapter weight digests are required.')
        if sha256(directory/'base/config.json') != BASE_CONFIG_SHA256:
            raise PipelineError('MODEL_ARCHITECTURE', 'Base configuration differs from the pinned revision.')
        for name,expected in RESOURCE_HASHES.items():
            if sha256(directory/'adapter'/name.replace('.jinja','.txt')) != expected:
                raise PipelineError('MODEL_PROCESSOR', 'Checkpoint processor/template identity differs.')
        config = json.loads((directory/'base/config.json').read_text())
        adapter = json.loads((directory/'adapter/adapter_config.json').read_text())
        if (config.get('model_type') != 'idefics3' or config.get('auto_map') or config.get('quantization_config')
                or adapter.get('base_model_name_or_path') != BASE_ID or adapter.get('peft_type') != 'LORA'):
            raise PipelineError('MODEL_ARCHITECTURE', 'Only the fixed built-in architecture is supported.')
        try:
            import torch
            from transformers import AutoModelForImageTextToText, AutoTokenizer, Idefics3Processor, Idefics3ImageProcessorPil
            from peft import LoraConfig, get_peft_model, set_peft_model_state_dict
            from safetensors.torch import load_file
            torch.set_num_threads(min(4, torch.get_num_threads()))
            self.torch = torch
            processor_config = json.loads((directory/'adapter/processor_config.json').read_text())
            tokenizer = AutoTokenizer.from_pretrained(directory/'adapter', local_files_only=True, trust_remote_code=False)
            self.processor = Idefics3Processor(
                image_processor=Idefics3ImageProcessorPil(**processor_config['image_processor']),
                tokenizer=tokenizer, image_seq_len=processor_config['image_seq_len'],
                chat_template=(directory/'adapter/chat_template.txt').read_text(encoding='utf-8'))
            base = AutoModelForImageTextToText.from_pretrained(directory/'base', local_files_only=True,
                trust_remote_code=False, use_safetensors=True, dtype=torch.float32, attn_implementation='sdpa')
            # Construct reviewed PEFT config, ignoring artifact auto_mapping/import paths.
            self.model = get_peft_model(base, LoraConfig(r=8, lora_alpha=16, lora_dropout=.05,
                target_modules=['q_proj','v_proj'], bias='none', inference_mode=True))
            weights = load_file(str(directory/'adapter/adapter_model.safetensors'), device='cpu')
            from peft import get_peft_model_state_dict
            expected = get_peft_model_state_dict(self.model)
            if set(weights) != set(expected) or any(weights[k].shape != expected[k].shape for k in weights):
                raise PipelineError('MODEL_COMPATIBILITY', 'LoRA tensor names/shapes do not exactly match the base architecture.')
            if any(not torch.isfinite(v).all() for v in weights.values()):
                raise PipelineError('MODEL_INTEGRITY', 'Adapter contains nonfinite weights.')
            result = set_peft_model_state_dict(self.model, weights)
            if result.unexpected_keys:
                raise PipelineError('MODEL_COMPATIBILITY', 'Adapter weights were not fully consumed.')
            loaded = get_peft_model_state_dict(self.model)
            if any(not torch.equal(loaded[k].cpu(), weights[k].to(loaded[k].dtype)) for k in weights):
                raise PipelineError('MODEL_INTEGRITY', 'Loaded adapter differs from the checkpoint tensors.')
            self.model.eval()
            self.identity = metadata.model_id
            self.environment = {'device':'cpu', 'dtype':'float32', 'checkpoint':identity[1],
                'base_revision':BASE_REVISION, 'adapter_sha256':identity[2], 'adapter_tensors':str(len(weights)),
                'cuda_available':str(torch.cuda.is_available()),
                'prompt_contract':'Optical build_batch / CDVQA prepare_batch; source reviewed 2026-11-19'}
        except (ImportError, OSError) as exc:
            raise PipelineError('MODEL_LOAD_FAILED', 'Local model dependency/resource could not be loaded; no fallback model used.') from exc

    def infer(self, request, inputs):
        if request.model_id != self.identity or request.task != IDENTITIES[self.identity][0]:
            raise PipelineError('MODEL_IDENTITY', 'Request cannot select a different adapter or task.')
        from PIL import Image
        messages = messages_for(request, len(inputs))
        images = [Image.fromarray(optical_pixels(item)) for item in inputs]
        prompt = self.processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        batch = self.processor(text=prompt, images=images, return_tensors='pt')
        batch=batch.to(self.environment['device'])
        max_input = 512 if request.task=='change_vqa' else 1024
        max_output = 48 if request.task=='change_vqa' else 192
        slots = int((batch['input_ids']==self.model.config.image_token_id).sum())
        if (batch['input_ids'].shape[-1] > max_input or batch['pixel_values'].ndim!=5
                or batch['pixel_values'].shape[1] != len(inputs) or slots != 64*len(inputs)):
            raise PipelineError('MODEL_RESOURCE_LIMIT', 'Processor token/image count exceeds the fixed budget.')
        started = time.perf_counter()
        try:
            with self.torch.inference_mode():
                output = self.model.generate(**batch, max_new_tokens=max_output, do_sample=False, num_beams=1, use_cache=True,
                    pad_token_id=self.processor.tokenizer.pad_token_id)
        except (MemoryError, self.torch.OutOfMemoryError) as exc:
            raise PipelineError('MODEL_MEMORY', 'Model memory budget exhausted; no result was generated.') from exc
        text = self.processor.batch_decode(output[:,batch['input_ids'].shape[-1]:], skip_special_tokens=True)[0].strip()
        if not text:
            raise PipelineError('MODEL_OUTPUT_INVALID', 'Model generated no answer.')
        self.environment.update(generation_seconds=str(time.perf_counter()-started),
            generation_max_new_tokens=str(max_output), image_tokens=str(slots),
            input_tokens=str(batch['input_ids'].shape[-1]), consumed_images=str(len(inputs)),
            generated_tokens=str(output.shape[-1]-batch['input_ids'].shape[-1]))
        self.environment['actual_image_preparation']=json.dumps([i.recipe for i in inputs],sort_keys=True)
        return RawPrediction(task=request.task, answer=text, evidence_image_ids=[i.recipe['image_id'] for i in inputs])

    def close(self):
        self.model = self.processor = None
        gc.collect()
