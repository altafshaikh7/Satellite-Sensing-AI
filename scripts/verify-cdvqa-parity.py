"""Compare serving with the reviewed Kaggle evaluation path on an identical-image control.

Does NOT execute notebook cells, train, change original files, or claim accuracy.
"""
import argparse
import ast
import gc
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--notebook',type=Path,required=True)
    p.add_argument('--export',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path,required=True)
    p.add_argument('--image',type=Path,required=True)
    p.add_argument('--after',type=Path,help='Optional genuine after image; default repeats the before image as a control.')
    p.add_argument('--question',default='Have the areas of buildings changed in the first image?')
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():raise SystemExit('Evidence exists; choose a new output.')
    import torch
    import numpy as np
    from PIL import Image
    from transformers import AutoProcessor,Idefics3ForConditionalGeneration
    from peft import PeftModel
    from backend.app.ai.lora import SmolVLMLoraAdapter,messages_for,sha256
    from backend.app.ai.preprocessing import PreparedArray
    from backend.app.schemas.models import ModelMetadata,InferenceRequest
    source='\n'.join(''.join(c['source']) for c in json.loads(args.notebook.read_text(encoding='utf-8'))['cells'] if c['cell_type']=='code')
    # Only the reviewed pure literal message-builder function, not arbitrary notebook code.
    tree=ast.parse(source)
    function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='build_user_message')
    forbidden=(ast.Call,ast.Import,ast.ImportFrom,ast.Attribute,ast.Subscript,ast.Assign,ast.For,ast.While)
    if any(isinstance(n,forbidden) for n in ast.walk(function)):raise RuntimeError('Message function is not the reviewed pure literal template.')
    namespace={}
    exec(compile(ast.Module(body=[function],type_ignores=[]),'<reviewed-message-only>','exec'),{'__builtins__':{}},namespace)
    question=args.question
    request=InferenceRequest(model_id='satquery_cdvqa_v1',model_version='1.0.0',task='change_vqa',preprocessing_version='1.0.0',question=question)
    notebook_messages=[namespace['build_user_message'](question)]
    assert notebook_messages==messages_for(request,2)
    folder=args.export.absolute()
    card=ModelMetadata.model_validate_json((folder/'metadata.json').read_text())
    runtime=SmolVLMLoraAdapter();runtime.load(card,folder/'resources')
    images=[];inputs=[]
    for i,path in enumerate([args.image,args.after or args.image],1):
        with Image.open(path) as im:images.append(im.convert('RGB'))
        arrays=np.moveaxis(np.asarray(images[-1]),-1,0).astype('float32')/255
        inputs.append(PreparedArray(arrays,np.ones(arrays.shape,bool),{'image_id':str(i)*32}))
    served=runtime.infer(request,inputs)
    template=runtime.processor.apply_chat_template(notebook_messages,add_generation_prompt=True,tokenize=False)
    served_batch=runtime.processor(text=template,images=images,return_tensors='pt')
    reference_processor=AutoProcessor.from_pretrained(args.checkpoint.absolute(),local_files_only=True,trust_remote_code=False)
    reference_processor.image_processor.do_image_splitting=False
    reference_processor.image_processor.size={'longest_edge':512}
    reference_processor.image_processor.max_image_size={'longest_edge':512}
    reference_prompt=reference_processor.apply_chat_template(notebook_messages,add_generation_prompt=True)
    reference_batch=reference_processor(text=[reference_prompt],images=images,return_tensors='pt')
    parity={k:torch.equal(v,reference_batch[k]) for k,v in served_batch.items()}
    assert parity and all(parity.values()),parity
    runtime.close();gc.collect()
    base=Idefics3ForConditionalGeneration.from_pretrained(folder/'resources/base',local_files_only=True,
        trust_remote_code=False,use_safetensors=True,dtype=torch.float32,attn_implementation='sdpa')
    reference=PeftModel.from_pretrained(base,folder/'resources/adapter',is_trainable=False,local_files_only=True).eval()
    with torch.inference_mode():
        output=reference.generate(**reference_batch,max_new_tokens=48,do_sample=False,num_beams=1,use_cache=True)
    decoded=reference_processor.tokenizer.decode(output[0,reference_batch['input_ids'].shape[-1]:],skip_special_tokens=True).strip()
    assert decoded==served.answer,(decoded,served.answer)
    report={'scope':'genuine supplied pair parity' if args.after else 'identical-image negative control, not genuine temporal validation',
        'notebook_sha256':sha256(args.notebook.absolute()),'image_sha256':sha256(args.image.absolute()),
        'after_sha256':sha256((args.after or args.image).absolute()),
        'message_parity':True,'batch_tensor_exact_parity':parity,'served_answer':served.answer,'reference_answer':decoded,
        'question':question,'device':'cpu','dtype':'float32','generation':'greedy, num_beams=1, max_new_tokens=48',
        'conclusion':'Raw answer reproduced through standard PEFT loading and notebook processor; correctness must be assessed against the separately recorded references.',
        'unverified':['Original training base revision','CUDA FP16 numerical parity','Independent genuine-pair accuracy']}
    args.output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report),flush=True)


if __name__=='__main__':main()
