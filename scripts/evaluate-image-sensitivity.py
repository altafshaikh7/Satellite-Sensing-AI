"""Operator-only image ablations with exact approved LoRA resources; no API bypass.

Cases JSON: list of {id, question, references, images:[{path,sha256}],
unrelated_images:[{path,sha256}]}. References apply ONLY to original images.
GPU experiments never alter production cards or weights. All paths are local.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.ai.lora import SmolVLMLoraAdapter, messages_for, sha256
from backend.app.ai.registry import inspect_artifacts
from backend.app.schemas.models import ModelMetadata, InferenceRequest
from backend.app.pipeline.files import safe_path
from training.scientific import sensitivity_summary


def load_images(items):
    from PIL import Image
    result = []
    for item in items:
        path = safe_path(Path(item['path']).absolute())
        if path.stat().st_size > 16*1024**2 or sha256(path) != item['sha256']:
            raise ValueError('Image hash/size mismatch')
        with Image.open(path) as im:
            if im.width*im.height > 4_000_000 or im.mode != 'RGB':
                raise ValueError('Expected bounded RGB benchmark image')
            result.append(im.copy())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', type=Path, required=True)
    parser.add_argument('--cases', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--device', choices=['cpu', 'cuda'], default='cpu')
    parser.add_argument('--variants', nargs='+', choices=['original', 'question_only', 'unrelated', 'reversed'],
                        default=['original', 'question_only', 'unrelated'])
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text(encoding='utf-8-sig'))
    if not 1 <= len(cases) <= 400 or len({c['id'] for c in cases}) != len(cases):
        raise ValueError('Invalid case count/identities')
    if 'original' not in args.variants or len(set(args.variants)) != len(args.variants):
        raise ValueError('Unique variants including original required')
    args.output.mkdir(parents=True, exist_ok=False)
    folder = args.export.resolve()
    card = ModelMetadata.model_validate_json((folder/'metadata.json').read_text())
    inspect_artifacts(card, folder/'resources')
    adapter = SmolVLMLoraAdapter(); results = []; started = time.perf_counter()
    try:
        adapter.load(card, folder/'resources')
        torch = adapter.torch
        if args.device == 'cuda':
            if not torch.cuda.is_available():
                raise ValueError('CUDA unavailable; no silent CPU fallback')
            torch.cuda.reset_peak_memory_stats()
            adapter.model.to('cuda')  # Float32, identical reviewed weights, offline only.
            torch.cuda.synchronize()
        adapter.environment['device'] = args.device
        adapter.environment['runtime_scope'] = 'Offline sensitivity experiment; production registry unchanged'
        vision = [(name, module) for name, module in adapter.model.named_modules() if name.endswith('.vision_model')]
        if len(vision) != 1:
            raise ValueError('Expected one reviewed vision encoder')
        visual_features = []
        def observe_vision(module, inputs, output):
            hidden = output.last_hidden_state.detach().float().cpu().contiguous()
            visual_features.append({'shape':list(hidden.shape), 'sha256':hashlib.sha256(hidden.numpy().tobytes()).hexdigest()})
        hook = vision[0][1].register_forward_hook(observe_vision)
        load_seconds = time.perf_counter()-started
        for case in cases:
            request = InferenceRequest(model_id=card.model_id, model_version=card.version,
                task=card.tasks[0], preprocessing_version=card.preprocessing_version, question=case['question'])
            if len(case['images']) != len(card.inputs):
                raise ValueError('Wrong case image count')
            for variant in args.variants:
                items = case['images']
                if variant == 'unrelated':
                    items = case['unrelated_images']
                    if len(items) != len(card.inputs) or {i['sha256'] for i in items} & {i['sha256'] for i in case['images']}:
                        raise ValueError('Unrelated controls must use different images')
                if variant == 'reversed':
                    if len(items) != 2:
                        raise ValueError('Reversal needs two images')
                    items = list(reversed(items))
                messages = messages_for(request, len(card.inputs))
                if variant == 'question_only':
                    messages[0]['content'] = [x for x in messages[0]['content'] if x['type'] != 'image']
                    items = []
                prompt = adapter.processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
                batch = adapter.processor(text=prompt, images=load_images(items) if items else None, return_tensors='pt')
                slots = int((batch['input_ids'] == adapter.model.config.image_token_id).sum())
                if slots != 64*len(items) or batch['input_ids'].shape[-1] > (512 if len(card.inputs)==2 else 1024):
                    raise ValueError('Processor token contract failed')
                if items and (batch['pixel_values'].ndim != 5 or batch['pixel_values'].shape[1] != len(items)):
                    raise ValueError('Image tensor contract failed')
                pixel_hashes = [hashlib.sha256(x.numpy().tobytes()).hexdigest() for x in batch['pixel_values'][0]] if items else []
                batch = batch.to(args.device)
                visual_features.clear()
                if args.device == 'cuda': torch.cuda.synchronize()
                start = time.perf_counter()
                with torch.inference_mode():
                    out = adapter.model.generate(**batch, max_new_tokens=48 if len(card.inputs)==2 else 192,
                        do_sample=False, num_beams=1, use_cache=True, pad_token_id=adapter.processor.tokenizer.pad_token_id)
                if args.device == 'cuda': torch.cuda.synchronize()
                answer = adapter.processor.batch_decode(out[:,batch['input_ids'].shape[-1]:], skip_special_tokens=True)[0].strip()
                record = dict(case_id=case['id'], variant=variant, question=case['question'],
                    references=case.get('references', []) if variant=='original' else [], raw_answer=answer,
                    image_sha256=[i['sha256'] for i in items], processed_pixel_sha256=pixel_hashes,
                    vision_encoder=vision[0][0], vision_features=list(visual_features),
                    image_tokens=slots, generation_seconds=time.perf_counter()-start,
                    status='EXECUTED', device=args.device, dtype='float32')
                results.append(record)
                with (args.output/'predictions.jsonl').open('a', encoding='utf-8') as fp: fp.write(json.dumps(record)+'\n')
                print(json.dumps({k:record[k] for k in ['case_id','variant','raw_answer']}), flush=True)
        report = sensitivity_summary(results)
        report.update(complete=True, load_seconds=load_seconds, model=dict(adapter.environment),
            device=args.device, torch=torch.__version__, cases_sha256=sha256(args.cases.resolve()),
            script_sha256=sha256(Path(__file__).resolve()),
            peak_cuda_allocated_bytes=torch.cuda.max_memory_allocated() if args.device=='cuda' else None,
            peak_cuda_reserved_bytes=torch.cuda.max_memory_reserved() if args.device=='cuda' else None,
            generation={'max_new_tokens':48 if len(card.inputs)==2 else 192,'do_sample':False,'num_beams':1})
        (args.output/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    except BaseException as exc:
        (args.output/'failed.json').write_text(json.dumps({'complete':False,'executed':len(results),'exception_type':type(exc).__name__}))
        raise
    finally:
        adapter.close()


if __name__ == '__main__':
    main()
