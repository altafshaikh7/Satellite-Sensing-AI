"""Run on Kaggle with SatQuery-AI-Datasets attached. Export 2–5 actual validation pairs.

No training/downloads. Uses Pillow for PNG validation and exact notebook joins; refuses
missing counterparts or annotations. Never guesses acquisition dates/georeferencing.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
from PIL import Image


def export_subset(source, output, count=3):
    source,output=Path(source),Path(output)
    if not 2<=count<=5:raise ValueError('Choose 2–5 validation pairs.')
    images=json.loads((source/'annotations/Val_images.json').read_text())['images']
    questions=json.loads((source/'annotations/Val_questions.json').read_text())['questions']
    def unique(rows):
        indexed={}
        for row in rows:
            identity=int(row['id'])
            if identity in indexed and indexed[identity]!=row:raise ValueError('Conflicting duplicate annotation ID.')
            indexed[identity]=row
        return indexed
    images=list(unique(images).values());questions=list(unique(questions).values())
    answers=unique(json.loads((source/'annotations/Val_answers.json').read_text())['answers'])
    grouped={}
    for image in sorted(images,key=lambda r:int(r['id'])):
        name=str(image['file_name'])
        if Path(name).name!=name or any(c in name for c in '/\\:') or not name.lower().endswith('.png'):raise ValueError('Unsafe image filename.')
        grouped.setdefault(name,[]).append(image)
    available=[]
    for name,image_records in grouped.items():
        ids={int(i['id']) for i in image_records}
        paths=[source/'cdvqa_val_subset'/role/name for role in ['im1','im2']]
        if any(p.exists() for p in paths) and not all(p.is_file() for p in paths):raise FileNotFoundError('Incomplete before/after pair: '+name)
        if all(p.is_file() for p in paths):
            dimensions=[]
            for path in paths:
                if path.is_symlink():raise ValueError('Image must be a regular local file.')
                with Image.open(path) as im:
                    if im.format!='PNG' or im.width*im.height>16_000_000:raise ValueError('Invalid or oversized PNG.')
                    dimensions.append(im.size);im.verify()
                with Image.open(path) as im:im.convert('RGB').load()
            if dimensions[0]!=dimensions[1]:raise ValueError('Pair dimensions differ.')
            rows=[]
            for question in questions:
                if int(question['img_id']) not in ids:continue
                if any(int(i) not in answers for i in question.get('answers_ids',[])):raise ValueError('Missing answer reference.')
                refs=[answers[int(i)] for i in question.get('answers_ids',[])]
                if not refs or any(int(a['question_id'])!=int(question['id']) for a in refs):raise ValueError('Question/answer join failed.')
                rows.append({'question':question,'answers':refs})
            for image in image_records:
                if 'questions_ids' in image and set(map(int,image['questions_ids']))!={int(r['question']['id']) for r in rows if int(r['question']['img_id'])==int(image['id'])}:raise ValueError('Image/question join failed.')
            if rows:available.append((image_records,paths,rows))
        if len(available)==count:break
    if len(available)!=count:raise FileNotFoundError('Not enough COMPLETE annotated validation pairs in the evaluation source.')
    archive=output.with_suffix('.zip')
    if archive.exists():raise FileExistsError('Archive exists; choose a new output.')
    output.mkdir(parents=True,exist_ok=False)
    manifest={'dataset':'CDVQA','split':'validation','source':'SatQuery-AI-Datasets/cdvqa/cdvqa_val_subset',
              'scope':'small integration subset; not representative accuracy','pairs':[]}
    for image_records,paths,rows in available:
        files=[]
        for role,path in zip(['im1','im2'],paths,strict=True):
            target=output/role/path.name;target.parent.mkdir(exist_ok=True);shutil.copyfile(path,target)
            digest=hashlib.sha256(target.read_bytes()).hexdigest()
            files.append({'role':'before' if role=='im1' else 'after','path':f'{role}/{path.name}','bytes':target.stat().st_size,'sha256':digest})
        manifest['pairs'].append({'image':image_records[0],'images':image_records,'files':files,'records':rows})
    manifest['unique_pairs']=len(available)
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as zipped:
        for path in sorted(output.rglob('*')):
            if path.is_file():zipped.write(path,path.relative_to(output).as_posix())
    return manifest,archive


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=Path('/kaggle/input/notebooks/altafshaikh7781/satquery-ai-datasets/cdvqa'))
    p.add_argument('--output',type=Path,default=Path('/kaggle/working/satquery_cdvqa_validation_3distinct_v2'))
    p.add_argument('--count',type=int,default=3)
    a=p.parse_args();manifest,archive=export_subset(a.source,a.output,a.count)
    print(json.dumps({'pairs':len(manifest['pairs']),'filenames':[p['image']['file_name'] for p in manifest['pairs']],'archive':str(archive)}))
