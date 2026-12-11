"""Offline SmolVLM LoRA experiment runner. Unexecuted until real resources are supplied.
SGD without momentum permits safe exact optimizer resume without pickle files.
"""
import argparse,hashlib,importlib.metadata,json,math,platform,time,re,shutil,os
from pathlib import Path
from backend.app.pipeline.files import canonical,safe_path
from training.contracts import Experiment,Manifest,read_json,image_path,compatible_config_hashes
from training.audit import audit,pixels
from training.exports import inventory,verify,seal
from training.objectives import answer_labels,sample_order,prompt,score
from training.precision import finish_update

def write(path,value):
    with Path(path).open('x',encoding='utf-8') as out:json.dump(value,out,indent=2,allow_nan=False)

def run(config,manifest,root,base,base_inventory,output,resume=None):
    cfg=Experiment.model_validate(config);m=Manifest.model_validate(manifest)
    report=audit(m.model_dump(mode='json'),root)
    if report['manifest_sha256']!=cfg.manifest_sha256:raise ValueError('Pinned dataset manifest hash differs')
    if m.preprocessing.modality!='optical' or m.preprocessing.representation!='rgb' or m.preprocessing.bands!=['red','green','blue']:raise ValueError('This runner is optical RGB only; SAR/fusion require dedicated specialists')
    if len({r.task=='change_vqa' for r in m.records})>1:raise ValueError('Separate temporal and single-image experiments required')
    verify(base,base_inventory['files'])
    if base_inventory.get('base_revision')!=cfg.base_revision:raise ValueError('Pinned base revision differs')
    base_config=read_json(Path(base)/'config.json')
    if base_config.get('model_type')!='idefics3' or base_config.get('auto_map') or base_config.get('quantization_config'):raise ValueError('Reviewed built-in unquantized Idefics3 base required')
    for name,version in cfg.dependencies.items():
        try:actual=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:raise ValueError('TRAINING_DEPENDENCY_MISSING: '+name) from None
        if actual!=version:raise ValueError('TRAINING_DEPENDENCY_VERSION: '+name)
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG",":4096:8")
    import torch
    from PIL import Image
    from transformers import AutoProcessor,AutoModelForImageTextToText
    from peft import LoraConfig,get_peft_model,PeftModel,get_peft_model_state_dict
    from safetensors.torch import save_file
    if not torch.cuda.is_available():raise ValueError('TRAINING_GPU_REQUIRED: no measured CUDA runtime')
    torch.manual_seed(cfg.seed);torch.cuda.manual_seed_all(cfg.seed)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    output=safe_path(Path(output).absolute());output.mkdir(parents=True,exist_ok=False)
    cfg_hash=hashlib.sha256(canonical(cfg)).hexdigest();start=0;best=None;bad=0;best_path=None
    write(output/'config.json',cfg.model_dump(mode='json'));write(output/'dataset-audit.json',report)
    write(output/'environment.json',{'python':platform.python_version(),'dependencies':cfg.dependencies,'gpu':torch.cuda.get_device_name(0),'vram_bytes':torch.cuda.get_device_properties(0).total_memory,'cuda':torch.version.cuda,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'optimizer':'SGD momentum=0; not a reproduction of V3 optimizer','precision':cfg.precision,'loss_scale':cfg.loss_scale if cfg.precision=='float16' else 1.0})
    processor=AutoProcessor.from_pretrained(base,local_files_only=True,trust_remote_code=False)
    model=AutoModelForImageTextToText.from_pretrained(base,local_files_only=True,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.float32).to('cuda')
    model=get_peft_model(model,LoraConfig(r=cfg.lora_rank,lora_alpha=2*cfg.lora_rank,lora_dropout=0.0,target_modules=cfg.target_modules,bias='none'))
    if resume:
        resume=safe_path(Path(resume).absolute());state=read_json(resume/'state.json')
        verify(resume,read_json(resume.with_suffix('.inventory.json'))['files'])
        if state['config_sha256'] not in compatible_config_hashes(cfg):raise ValueError('Resume configuration differs')
        start=state['step'];best=state['best_loss'];bad=state['bad_evaluations'];best_path=resume.parent/state['best_checkpoint']
        if not re.fullmatch(r'checkpoint-\d+',state['best_checkpoint']) or not 0<=start<cfg.steps:raise ValueError('Invalid resume step/best checkpoint')
        if not best_path.is_dir():raise ValueError('Previous best checkpoint missing')
        best_inventory=read_json(best_path.with_suffix('.inventory.json'))
        verify(best_path,best_inventory['files'])
        previous_best=best_path;best_path=output/previous_best.name
        shutil.copytree(previous_best,best_path)
        write(best_path.with_suffix('.inventory.json'),best_inventory)
        best_step=read_json(best_path/'state.json')['step']
        shutil.copyfile(previous_best.parent/f'evaluation-{best_step}.json',output/f'evaluation-{best_step}.json')
        model=model.unload();model=PeftModel.from_pretrained(model,resume,is_trainable=True,local_files_only=True)
    train=[r for r in m.records if r.split=='train'];val=[r for r in m.records if r.split=='validation']
    if len(val)>1000:raise ValueError('Validation generation exceeds explicit 1000-record budget')
    params=[p for p in model.parameters() if p.requires_grad]
    optimizer=torch.optim.SGD(params,lr=cfg.learning_rate,momentum=0)
    # Static loss scaling has no hidden optimizer/scaler state to lose at resume.
    # Abort on overflow instead of silently skipping updates or changing precision.
    scale=cfg.loss_scale if cfg.precision=='float16' else 1.0
    def autocast():
        return torch.autocast('cuda',dtype=torch.float16,enabled=cfg.precision=='float16')
    def batch(record,answer=False):
        images=[]
        for im in record.images:
            a,_=pixels(image_path(root,im),m.preprocessing)
            import numpy as np
            images.append(Image.fromarray(np.rint(np.moveaxis(a,0,-1)*255).astype('uint8')))
        messages=prompt(record)
        prefix=processor.apply_chat_template(messages,add_generation_prompt=True,tokenize=False)
        inp=processor(text=prefix,images=images,return_tensors='pt')
        if answer:
            full=processor.apply_chat_template(messages+[{'role':'assistant','content':[{'type':'text','text':record.answer}]}],add_generation_prompt=False,tokenize=False)
            data=processor(text=full,images=images,return_tensors='pt')
            # Mask image tokens as well as the entire user prompt. Never train on padded labels.
            labels=answer_labels(data['input_ids'][0].tolist(),inp['input_ids'][0].tolist(),{model.config.image_token_id,processor.tokenizer.pad_token_id})
            data['labels']=torch.tensor([labels]);inp=data
        if inp['input_ids'].shape[-1]>cfg.max_tokens:raise ValueError('Token budget exceeded; no silent answer truncation')
        return inp.to('cuda')
    def evaluate(step):
        model.eval();predictions={};losses=[];started=time.monotonic()
        with torch.inference_mode():
            for r in val:
                with autocast():loss=float(model(**batch(r,True)).loss)
                if not math.isfinite(loss):raise ValueError('Nonfinite validation loss')
                losses.append(loss);b=batch(r)
                with autocast():out=model.generate(**b,max_new_tokens=cfg.max_new_tokens,do_sample=False,use_cache=True)
                predictions[r.id]=processor.batch_decode(out[:,b['input_ids'].shape[-1]:],skip_special_tokens=True)[0].strip()
        value={'step':step,'split':'validation','manifest_sha256':cfg.manifest_sha256,'predictions':predictions,'metrics':score(val,predictions),'mean_loss':sum(losses)/len(losses),'seconds':time.monotonic()-started,'official_benchmark':False,'caption_metric':'Not computed; human and established caption evaluation still required'}
        write(output/f'evaluation-{step}.json',value);return value
    try:
        initial=evaluate(start) if not (output/f'evaluation-{start}.json').exists() else read_json(output/f'evaluation-{start}.json');best=initial['mean_loss'] if best is None else best
        # Save a valid initial adapter, including when resuming into a new immutable run folder.
        def save(step):
            checkpoint=output/f'checkpoint-{step}';checkpoint.mkdir(exist_ok=False)
            tensors={k:v.detach().cpu().contiguous().clone() for k,v in get_peft_model_state_dict(model).items()}
            save_file(tensors,str(checkpoint/'adapter_model.safetensors'))
            model.peft_config['default'].save_pretrained(checkpoint)
            write(checkpoint/'state.json',{'step':step,'config_sha256':cfg_hash,'best_loss':best,'bad_evaluations':bad,'best_checkpoint':(best_path or checkpoint).name})
            write(checkpoint.with_suffix('.inventory.json'),{'files':inventory(checkpoint)})
            return checkpoint
        if not resume:best_path=save(0)
        for step in range(start+1,cfg.steps+1):
            torch.manual_seed(cfg.seed+step);torch.cuda.manual_seed_all(cfg.seed+step)
            model.train();optimizer.zero_grad();total=0.0
            for record in sample_order(train,cfg.seed,step,cfg.accumulation,balance_answers=cfg.balance_answers):
                with autocast():loss=model(**batch(record,True)).loss
                if not torch.isfinite(loss):raise ValueError('Nonfinite training loss')
                total+=float(loss.detach())/cfg.accumulation;(loss*scale/cfg.accumulation).backward()
            norm=finish_update(params,optimizer,scale)
            with (output/'loss.jsonl').open('a',encoding='utf-8') as log:log.write(json.dumps({'step':step,'loss':total,'gradient_norm':float(norm)},allow_nan=False)+'\n')
            if step%cfg.eval_every==0 or step==cfg.steps:
                evaluation=evaluate(step);improved=evaluation['mean_loss']<best
                if improved:best=evaluation['mean_loss'];bad=0;best_path=output/f'checkpoint-{step}'
                else:bad+=1
                save(step)
                if bad>=cfg.patience:break
        # Reload selected adapter from safe resources; merged export remains UNAPPROVED.
        verify(best_path,read_json(best_path.with_suffix('.inventory.json'))['files'])
        model=model.unload();model=PeftModel.from_pretrained(model,best_path,local_files_only=True)
        merged=model.merge_and_unload();directory=output/'merged';directory.mkdir()
        merged.save_pretrained(directory,safe_serialization=True);processor.save_pretrained(directory,save_jinja_files=False)
        evaluation_path=best_path.parent/f"evaluation-{read_json(best_path/'state.json')['step']}.json"
        provenance={**cfg.model_dump(mode='json'),'preprocessing':m.preprocessing.model_dump(mode='json'),'evaluation_sha256':hashlib.sha256(evaluation_path.read_bytes()).hexdigest(),'limitations':['Validation loss selection only; independent tests, ablations, caption metrics and local preprocessing parity required.','No runtime approval; remote execution evidence requires operator review.']}
        seal(directory,provenance,output/'export.json')
        write(output/'completed.json',{'training_executed':True,'optimizer_updates':step-start if cfg.steps>start else 0,'best_checkpoint':str(best_path),'selected_step':read_json(best_path/'state.json')['step'],'improved_over_initial_validation_loss':best<initial['mean_loss'],'approved':False,'independent_evaluation':False})
    except BaseException as exc:
        write(output/'failed.json',{'training_completed':False,'exception_type':type(exc).__name__,'approved':False})
        raise

def main():
    p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--manifest',required=True);p.add_argument('--root',required=True);p.add_argument('--base',required=True);p.add_argument('--base-inventory',required=True);p.add_argument('--output',required=True);p.add_argument('--resume');a=p.parse_args()
    run(read_json(a.config),read_json(a.manifest),a.root,a.base,read_json(a.base_inventory),a.output,a.resume)
if __name__=='__main__':main()
