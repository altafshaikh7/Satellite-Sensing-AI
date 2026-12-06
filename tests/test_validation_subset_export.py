"""Synthetic filesystem/annotation checks; no genuine dataset availability claim."""
import importlib.util
import json
from pathlib import Path
import pytest
from PIL import Image

spec=importlib.util.spec_from_file_location('subset_export',Path(__file__).resolve().parents[1]/'scripts/export-cdvqa-validation-subset.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def fixture(tmp_path,count=2):
    source=tmp_path/'source';(source/'annotations').mkdir(parents=True)
    images=[];questions=[];answers=[]
    for i in range(1,count+1):
        name=f'{i}.png';images.append({'id':i,'file_name':name})
        questions.append({'id':i,'img_id':i,'question':'Synthetic fixture?','type':'fixture','answers_ids':[i]})
        answers.append({'id':i,'question_id':i,'answer':'fixture'})
        for role in ['im1','im2']:
            folder=source/'cdvqa_val_subset'/role;folder.mkdir(parents=True,exist_ok=True)
            Image.new('RGB',(8,8),(10+i,20,30 if role=='im1' else 50)).save(folder/name)
    for name,key,value in [('images','images',images),('questions','questions',questions),('answers','answers',answers)]:
        (source/f'annotations/Val_{name}.json').write_text(json.dumps({key:value}))
    return source


def test_subset_preserves_file_hashes_roles_and_joins(tmp_path):
    source=fixture(tmp_path)
    manifest,archive=module.export_subset(source,tmp_path/'export',2)
    assert archive.is_file() and len(manifest['pairs'])==2
    for pair in manifest['pairs']:
        assert [f['role'] for f in pair['files']]==['before','after']
        assert pair['records'][0]['question']['img_id']==pair['image']['id']
        for file in pair['files']:
            assert (tmp_path/'export'/file['path']).read_bytes()==(source/'cdvqa_val_subset'/file['path']).read_bytes()


def test_subset_missing_pair_fails_without_creating_output(tmp_path):
    source=fixture(tmp_path)
    # Omit a counterpart by choosing a different nonexistent dataset subtree.
    (source/'cdvqa_val_subset/im2/2.png').rename(source/'cdvqa_val_subset/im2/not-a-pair.png')
    with pytest.raises(FileNotFoundError):module.export_subset(source,tmp_path/'export',2)
    assert not (tmp_path/'export').exists()


def test_subset_refuses_overwrite(tmp_path):
    source=fixture(tmp_path);(tmp_path/'export').mkdir()
    with pytest.raises(FileExistsError):module.export_subset(source,tmp_path/'export',2)


def test_repeated_filename_counts_once_and_preserves_all_questions(tmp_path):
    source=fixture(tmp_path)
    p=source/'annotations/Val_images.json';images=json.loads(p.read_text())
    images['images'].append({'id':3,'file_name':'1.png'})
    images['images'].append(dict(images['images'][0]))  # Exact duplicate ID deduplicated.
    p.write_text(json.dumps(images))
    p=source/'annotations/Val_questions.json';q=json.loads(p.read_text())
    q['questions'].append({'id':3,'img_id':3,'question':'Another?','type':'fixture','answers_ids':[3]});p.write_text(json.dumps(q))
    p=source/'annotations/Val_answers.json';a=json.loads(p.read_text())
    a['answers'].append({'id':3,'question_id':3,'answer':'fixture'});p.write_text(json.dumps(a))
    m,z=module.export_subset(source,tmp_path/'export',2)
    assert m['unique_pairs']==2 and len(m['pairs'][0]['records'])==2
    assert {i['id'] for i in m['pairs'][0]['images']}=={1,3}
    import zipfile
    with zipfile.ZipFile(z) as archive:assert len(archive.namelist())==5
    with pytest.raises(FileNotFoundError):module.export_subset(source,tmp_path/'not-three',3)


@pytest.mark.parametrize('failure',['corrupt','dimensions','duplicate_id','missing_answer','archive_exists'])
def test_invalid_subset_rejected_before_writes(tmp_path,failure):
    source=fixture(tmp_path)
    if failure=='corrupt':(source/'cdvqa_val_subset/im1/1.png').write_bytes(b'broken')
    if failure=='dimensions':Image.new('RGB',(9,8)).save(source/'cdvqa_val_subset/im2/1.png')
    if failure=='duplicate_id':
        p=source/'annotations/Val_images.json';v=json.loads(p.read_text());v['images'].append({'id':1,'file_name':'other.png'});p.write_text(json.dumps(v))
    if failure=='missing_answer':(source/'annotations/Val_answers.json').write_text('{"answers": []}')
    if failure=='archive_exists':(tmp_path/'export.zip').write_bytes(b'preserve')
    with pytest.raises((ValueError,OSError)):module.export_subset(source,tmp_path/'export',2)
    assert not (tmp_path/'export').exists()


def test_three_distinct_pairs_produce_exactly_six_images(tmp_path):
    source=fixture(tmp_path,count=3)
    m,z=module.export_subset(source,tmp_path/'three',3)
    import zipfile
    assert len({p['image']['file_name'] for p in m['pairs']})==3
    with zipfile.ZipFile(z) as f:
        assert len(f.namelist())==7
        assert sum(n.startswith('im1/') for n in f.namelist())==3
        assert sum(n.startswith('im2/') for n in f.namelist())==3
