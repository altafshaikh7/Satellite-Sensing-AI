"""Rules for bounded automatic workflows on the supported input profiles."""
import pytest
from pydantic import ValidationError
from backend.app.service import Query, route


@pytest.mark.parametrize('text,modalities,expected', [
    ('Describe the land-cover and major objects visible in this image.', ['optical'], ['vqa']),
    ('Highlight the water body referred to in the query.', ['optical'], ['grounding']),
    ('What changed between these two dates, and where did the change occur?', ['optical']*2,
     ['change_vqa','change_detection']),
    ('Has the built-up area increased, decreased, or remained unchanged?', ['optical']*2,['change_vqa']),
    ('Did vegetation increase?', ['optical']*2, ['change_vqa']),
    ('Map changed pixels', ['optical']*2, ['change_detection']),
    ('Which land cover is present?', ['sar'], ['sar_interpretation']),
    ('Use the optical and SAR images together to identify built-up and water-covered regions.',
     ['optical','sar'], ['optical_sar']),
])
def test_automatic(text, modalities, expected):
    steps, error = route(Query(question=text,image_ids=['a']*len(modalities)), modalities)
    assert not error and [step[0] for step in steps]==expected


def test_clause_isolation_and_bounds():
    q=Query(question='Inspect metadata THEN Is water present?',image_ids=['a'])
    assert route(q,['optical'])==([('inspect','Inspect metadata'),('vqa','Is water present?')],None)
    q=Query(question=';'.join(['What changed where?']*3),image_ids=['a','b'])
    assert route(q,['optical']*2)==([], 'WORKFLOW_LIMIT')


def test_confirmation_is_scoped():
    flags=dict(image_ids=['a','b'],fusion_task='binary',encoded_order_confirmed=True)
    assert Query(question='Use optical and SAR',**flags).task is None
    with pytest.raises(ValidationError):
        Query(question='Is there water?',**flags)
