from test_cdvqa_archive import evaluation


def row(answer,refs):
    return dict(raw_answer=answer,scored_references=refs,question_type='change_or_not',
                correct=answer in refs,runtime={'generation_seconds':'2'})


def test_confusion_includes_errors_and_separates_non_binary():
    m=evaluation.metrics([row('yes',['yes']),row('no',['no']),row('yes',['no']),row('no',['yes']),row('maybe',['yes'])])
    assert m['binary_confusion']==dict(tp=1,tn=1,fp=1,fn=1,non_binary=1)
    assert m['normalized_exact_match']==.4 and m['precision']==m['recall']==m['f1']==.5
    assert m['false_positive_rate']==m['false_negative_rate']==.5


def test_unscored_reversed_control_is_not_counted_as_wrong():
    m=evaluation.metrics([row('yes',[])])
    assert m['scored']==0 and m['normalized_exact_match'] is None
    assert m['precision'] is None and m['generation_seconds']['mean']==2


def test_normalization_and_empty_sample():
    m=evaluation.metrics([row(' YES. ',['yes'])])
    assert m['normalized_exact_match']==1 and m['raw_exact_match']==0
    assert evaluation.metrics([])['generation_seconds']['mean'] is None
