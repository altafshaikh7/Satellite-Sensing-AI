import pytest
from training.scientific import historical_cdvqa_sample, opposing_questions, sensitivity_summary


def test_historical_sample_is_order_independent_and_balanced():
    rows = [dict(question_id=i*10+j, question_type=str(i)) for i in range(8) for j in range(6)]
    sample = historical_cdvqa_sample(rows, 3)
    assert sample == historical_cdvqa_sample(list(reversed(rows)), 3)
    assert len(sample) == 24 and len({r['question_id'] for r in sample}) == 24
    assert all(sum(r['question_type'] == str(i) for r in sample) == 3 for i in range(8))


@pytest.mark.parametrize('rows,count', [([], 1), ([dict(question_id=1, question_type='a')]*2, 1),
    ([dict(question_id=i, question_type=str(i)) for i in range(8)], 2)])
def test_historical_sample_rejects_invalid_inputs(rows, count):
    with pytest.raises(ValueError):
        historical_cdvqa_sample(rows, count)


def test_opposing_questions_excludes_ambiguous_and_nonbinary():
    rows = [dict(question='Water changed?', references=r) for r in [['yes'], ['no'], ['yes', 'no'], ['50%']]]
    result = opposing_questions(rows)['water changed']
    assert len(result['yes']) == len(result['no']) == 1


def test_controls_never_inherit_reference_accuracy():
    rows = [dict(case_id='1', variant='original', raw_answer='Yes.', references=['no']),
            dict(case_id='1', variant='question_only', raw_answer='yes', references=['yes'])]
    out = sensitivity_summary(rows)
    assert out['correct'] == 0 and out['scored_count'] == 1
    assert out['controls']['question_only'] == dict(count=1, unchanged_answers=1)
    assert not out['broad_accuracy_claim']


@pytest.mark.parametrize('rows', [
    [dict(case_id='1', variant='question_only')],
    [dict(case_id='1', variant='original')]*2])
def test_invalid_control_join(rows):
    with pytest.raises(ValueError):
        sensitivity_summary(rows)


def test_sensitivity_image_hash_and_rgb_contract(tmp_path):
    import importlib.util
    import hashlib
    from pathlib import Path
    from PIL import Image
    path = Path(__file__).resolve().parents[1]/'scripts/evaluate-image-sensitivity.py'
    spec = importlib.util.spec_from_file_location('sensitivity_cli', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    image = tmp_path/'image.png'
    Image.new('RGB', (4, 4), 'red').save(image)
    entry = dict(path=str(image), sha256=hashlib.sha256(image.read_bytes()).hexdigest())
    assert module.load_images([entry])[0].size == (4, 4)
    with pytest.raises(ValueError, match='hash'):
        module.load_images([{**entry, 'sha256':'0'*64}])
    Image.new('L', (4, 4)).save(image)
    entry['sha256'] = hashlib.sha256(image.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match='RGB'):
        module.load_images([entry])
