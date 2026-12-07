"""Offline operator evaluation of a bounded, hash-checked CDVQA ZIP; no HTTP bypass.

Never executes archive/notebook code, extracts archive paths, or modifies checkpoints.
Repeated annotation image records are retained but NOT counted as unique image pairs.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import time
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def require(condition,message):
    if not condition:raise ValueError(message)


def audit_archive(path):
    from PIL import Image
    path=Path(path)
    require(path.stat().st_size<=64*1024**2,'Archive exceeds limit')
    archive=path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        entries=z.infolist()
        require(1<=len(entries)<=32,'Unexpected archive member count')
        names=[i.filename for i in entries]
        require(len(set(n.casefold() for n in names))==len(names),'Duplicate archive member')
        require(sum(i.file_size for i in entries)<=128*1024**2,'Archive expansion exceeds limit')
        for i in entries:
            p=PurePosixPath(i.filename)
            require(not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename
                    and ':' not in i.filename and str(p)==i.filename,'Unsafe archive path')
            require(not i.is_dir() and not i.flag_bits&1 and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),'Nonregular/encrypted archive member')
            require(i.file_size<=16*1024**2 and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),'Unsupported/oversized archive member')
        require('manifest.json' in names and z.getinfo('manifest.json').file_size<2*1024**2,'Manifest missing/oversized')
        def unique_keys(pairs):
            result={}
            for key,value in pairs:
                require(key not in result,'Duplicate JSON key');result[key]=value
            return result
        raw=z.read('manifest.json');manifest=json.loads(raw,object_pairs_hook=unique_keys)
        require(manifest['dataset']=='CDVQA' and manifest['split']=='validation','Unexpected dataset/split')
        require(1<=len(manifest['pairs'])<=100,'Invalid record count')
        blobs={};rows=[];image_ids={};qids=set();aids=set();declared={};dimensions={}
        for pair in manifest['pairs']:
            ims=pair.get('images',[pair['image']]);name=pair['image']['file_name']
            require(re.fullmatch(r'[A-Za-z0-9_-]+\.png',name) is not None,'Unsafe PNG filename')
            ids=set()
            for im in ims:
                identity=int(im['id']);require(identity not in image_ids,'Duplicate image ID')
                require(im['file_name']==name,'Image filename mismatch')
                image_ids[identity]=im;ids.add(identity)
            require([f['role'] for f in pair['files']]==['before','after'],'Wrong image order')
            for role,f in zip(['im1','im2'],pair['files'],strict=True):
                key=f['path'];require(key==f'{role}/{name}','Role/path mismatch')
                require(key not in declared or declared[key]==f,'Conflicting repeated file metadata')
                declared[key]=f
                if key not in blobs:
                    data=z.read(key)
                    require(len(data)==f['bytes'] and hashlib.sha256(data).hexdigest()==f['sha256'],'Image hash/size mismatch')
                    with Image.open(io.BytesIO(data)) as im:
                        require(im.format=='PNG' and im.width*im.height<=16_000_000 and im.mode=='RGB','Unsupported PNG')
                        dimensions[key]=list(im.size);im.verify()
                    with Image.open(io.BytesIO(data)) as im:im.load()
                    blobs[key]=data
            require(dimensions[f'im1/{name}']==dimensions[f'im2/{name}'],'Pair dimension mismatch')
            for record in pair['records']:
                q=record['question'];qid=int(q['id']);refs=record['answers']
                require(qid not in qids and int(q['img_id']) in ids,'Invalid/duplicate question join');qids.add(qid)
                require(isinstance(q['question'],str) and 0<len(q['question'])<=4000,'Invalid question')
                require(refs and len(set(q['answers_ids']))==len(q['answers_ids']) and set(map(int,q['answers_ids']))=={int(a['id']) for a in refs},'Missing answer reference')
                for a in refs:
                    aid=int(a['id']);require(aid not in aids and int(a['question_id'])==qid,'Invalid/duplicate answer join');aids.add(aid)
                    require(isinstance(a['answer'],str) and bool(a['answer'].strip()),'Empty answer')
                rows.append({'question_id':qid,'image_id':int(q['img_id']),'file_name':name,
                    'question_type':q['type'],'question':q['question'],'references':[a['answer'] for a in refs]})
            for im in ims:
                if 'questions_ids' in im:require(set(map(int,im['questions_ids']))=={r['question_id'] for r in rows if r['image_id']==int(im['id'])},'Image question IDs mismatch')
        require(set(names)=={'manifest.json',*blobs},'Undeclared archive members')
    unique_names=sorted({r['file_name'] for r in rows})
    audit={'archive_sha256':hashlib.sha256(archive).hexdigest(),'manifest_sha256':hashlib.sha256(raw).hexdigest(),
        'annotation_image_records':len(image_ids),'unique_pairs':len(unique_names),'questions':len(rows),
        'files':list(declared.values()),'dimensions':dimensions,'filenames':unique_names,
        'integrity_verified':True,'annotation_joins_verified':True,
        'source_authenticated':False,'split_independence_verified':False,
        'limitations':['Unsigned supplied manifest verifies internal consistency, not independent Kaggle origin or geographic disjointness.',
                       'Annotation image records are not distinct physical image pairs.']}
    return audit,rows,blobs


def normalize(value):
    return ' '.join(str(value).casefold().strip().split()).strip(' \t\n\r.,!?;:\"\'`“”‘’')


def metrics(rows):
    """Keep unscored controls and non-binary generations out of binary counts."""
    scored=[r for r in rows if r['scored_references']]
    counts=dict(tp=0,tn=0,fp=0,fn=0,non_binary=0)
    for r in scored:
        refs={normalize(v) for v in r['scored_references']}
        if len(refs)!=1 or not refs <= {'yes','no'}:continue
        actual=normalize(r['raw_answer']);expected=next(iter(refs))
        if actual not in ('yes','no'):counts['non_binary']+=1;continue
        counts[{('yes','yes'):'tp',('no','no'):'tn',('yes','no'):'fp',('no','yes'):'fn'}[actual,expected]]+=1
    def ratio(a,b):return a/b if b else None
    tp,tn,fp,fn=(counts[k] for k in ('tp','tn','fp','fn'))
    times=sorted(float(r['runtime']['generation_seconds']) for r in rows if 'generation_seconds' in r.get('runtime',{}))
    return {'executed':len(rows),'scored':len(scored),
        'normalized_exact_match':ratio(sum(normalize(r['raw_answer']) in {normalize(v) for v in r['scored_references']} for r in scored),len(scored)),
        'raw_exact_match':ratio(sum(r['raw_answer'] in r['scored_references'] for r in scored),len(scored)),
        'binary_confusion':counts,'precision':ratio(tp,tp+fp),'recall':ratio(tp,tp+fn),
        'f1':ratio(2*tp,2*tp+fp+fn),'false_positive_rate':ratio(fp,fp+tn),'false_negative_rate':ratio(fn,fn+tp),
        'binary_scope':'Only unambiguous yes/no references and yes/no predictions; non-binary outputs counted separately.',
        'generation_seconds':{'count':len(times),'min':min(times) if times else None,'max':max(times) if times else None,
            'mean':sum(times)/len(times) if times else None},
        'per_question_type':{kind:{'count':len(group),'correct':sum(bool(r['correct']) for r in group)}
            for kind in sorted({r['question_type'] for r in scored})
            for group in [[r for r in scored if r['question_type']==kind]]}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--zip',type=Path,required=True);p.add_argument('--export',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--controls',action='store_true')
    p.add_argument('--reversed-control',action='store_true',help='Run swapped images without assigning unsupported ground truth.')
    a=p.parse_args();a.export=a.export.absolute();audit,rows,blobs=audit_archive(a.zip)
    a.output.mkdir(parents=True,exist_ok=False)
    (a.output/'audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    print(json.dumps(audit),flush=True)
    import numpy as np
    from PIL import Image
    from backend.app.ai.lora import SmolVLMLoraAdapter,sha256
    from backend.app.ai.preprocessing import PreparedArray
    from backend.app.ai.registry import inspect_artifacts
    from backend.app.schemas.models import ModelMetadata,InferenceRequest
    card=ModelMetadata.model_validate_json((a.export/'metadata.json').read_text())
    require(card.model_id=='satquery_cdvqa_v1','Expected CDVQA V1')
    inspect_artifacts(card,a.export/'resources')
    adapter=SmolVLMLoraAdapter();results=[];start=time.perf_counter()
    try:
        adapter.load(card,a.export.absolute()/'resources')
        load_seconds=time.perf_counter()-start
        for variant in ['temporal']+(['before_before','after_after'] if a.controls else [])+(['reversed'] if a.reversed_control else []):
            for row in rows:
                inputs=[]
                roles={'temporal':['im1','im2'],'before_before':['im1','im1'],'after_after':['im2','im2'],'reversed':['im2','im1']}[variant]
                for index,role in enumerate(roles):
                    data=blobs[f'{role}/{row["file_name"]}']
                    with Image.open(io.BytesIO(data)) as im:values=np.moveaxis(np.asarray(im.convert('RGB')),-1,0).astype('float32')/255
                    inputs.append(PreparedArray(values,np.ones(values.shape,bool),{'image_id':f'{index+1:032x}',
                        'role':['before','after'][index],'sha256':hashlib.sha256(data).hexdigest(),'scope':variant}))
                request=InferenceRequest(model_id=card.model_id,model_version=card.version,task='change_vqa',preprocessing_version=card.preprocessing_version,question=row['question'])
                prediction=adapter.infer(request,inputs)
                references=row['references'] if variant=='temporal' else ['no'] if variant in ('before_before','after_after') and row['question_type']=='change_or_not' else []
                result={**row,'variant':variant,'scored_references':references,'raw_answer':prediction.answer,
                    'correct':normalize(prediction.answer) in {normalize(x) for x in references} if references else None,
                    'status':'EXECUTED','runtime':dict(adapter.environment)}
                results.append(result)
                with (a.output/'predictions.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(result)+'\n')
                print(json.dumps({k:result[k] for k in ['question_id','variant','raw_answer','correct']}),flush=True)
    finally:
        adapter.close()
        groups={}
        for variant in sorted({r['variant'] for r in results}):
            measured=[r for r in results if r['variant']==variant]
            groups[variant]={'executed':len(measured),'correct':sum(r['correct'] is True for r in measured),
                'false_positive':sum(normalize(r['raw_answer'])=='yes' and list(map(normalize,r['scored_references']))==['no'] for r in measured),
                'false_negative':sum(normalize(r['raw_answer'])=='no' and list(map(normalize,r['scored_references']))==['yes'] for r in measured)}
        report={'audit':audit,'groups':groups,'metrics':{v:metrics([r for r in results if r['variant']==v]) for v in groups},
            'load_seconds':locals().get('load_seconds'),'elapsed_seconds':time.perf_counter()-start,
            'complete':len(results)==len(rows)*((3 if a.controls else 1)+int(a.reversed_control)),'scoring':'Notebook normalized exact match: casefold, whitespace, exterior punctuation; any reference.',
            'script_sha256':sha256(Path(__file__).absolute()),'broad_accuracy_claim':False}
        (a.output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report),flush=True)


if __name__=='__main__':main()
