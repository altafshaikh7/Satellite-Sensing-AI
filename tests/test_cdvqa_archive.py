import importlib.util
import json
from pathlib import Path
import zipfile
import pytest
from test_validation_subset_export import fixture,module as exporter

spec=importlib.util.spec_from_file_location('cdvqa_eval',Path(__file__).resolve().parents[1]/'scripts/evaluate-cdvqa-subset.py')
evaluation=importlib.util.module_from_spec(spec);spec.loader.exec_module(evaluation)


def test_archive_integrity_and_question_joins(tmp_path):
    source=fixture(tmp_path);m,z=exporter.export_subset(source,tmp_path/'export',2)
    audit,rows,blobs=evaluation.audit_archive(z)
    assert audit['unique_pairs']==2 and audit['questions']==2 and len(blobs)==4
    assert not audit['source_authenticated'] and not audit['split_independence_verified']


@pytest.mark.parametrize('failure',['hash','answer_join','role','traversal','duplicate','extra','missing','dimensions'])
def test_archive_rejects_invalid_content(tmp_path,failure):
    source=fixture(tmp_path);m,z=exporter.export_subset(source,tmp_path/'export',2)
    with zipfile.ZipFile(z) as f:files={n:f.read(n) for n in f.namelist()}
    if failure=='hash':m['pairs'][0]['files'][0]['sha256']='0'*64
    if failure=='answer_join':m['pairs'][0]['records'][0]['answers'][0]['question_id']=900
    if failure=='role':m['pairs'][0]['files'].reverse()
    if failure=='traversal':files['../outside.txt']=b'not extracted'
    if failure=='extra':files['extra.txt']=b'not allowed'
    if failure=='missing':del files['im2/1.png']
    if failure=='dimensions':m['pairs'][0]['image']['file_name']='different.png'
    files['manifest.json']=json.dumps(m).encode();out=tmp_path/'bad.zip'
    with zipfile.ZipFile(out,'x') as f:
        for name,data in files.items():f.writestr(name,data)
        if failure=='duplicate':f.writestr('manifest.json',b'{}')
    with pytest.raises((ValueError,KeyError)):evaluation.audit_archive(out)
    assert not (tmp_path/'outside.txt').exists()


def test_scoring_normalization():
    assert evaluation.normalize(' Yes. \n')=='yes'
    assert evaluation.normalize('not yes')!='yes'
