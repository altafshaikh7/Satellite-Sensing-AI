"""Fresh manually labelled intents. Score dispatch separately from run eligibility."""
from types import SimpleNamespace
import hashlib
import secrets

from fastapi.testclient import TestClient
import pytest

from test_application import application, raster_bytes, upload
from backend.app.api import create_app
from backend.app.ai.optical import rgb_mapping
from backend.app.pipeline.files import PipelineError
from backend.app.service import Query, route, assessment

CHALLENGE = [
    ('Are rooftops visible?', 'O', 'vqa'),
    ('Summarize visible terrain', 'O', 'vqa'),
    ('Which crops are visible?', 'S', 'sar_interpretation'),
    ('Interpret the backscatter', 'S', 'sar_interpretation'),
    ('Did the shoreline decrease?', 'OO', 'change_vqa'),
    ('Segment changes near this coastline', 'OO', 'change_detection'),
    ('What changed and where exactly?', 'OO', 'change_vqa+change_detection'),
    ('In both images, are fields visible?', 'OS', 'optical_sar'),
    ('Using both images, is ice present?', 'OO', 'AMBIGUOUS_QUERY'),
    ('Using both images, is ice present?', 'SO', 'AMBIGUOUS_QUERY'),
    ('Using both images, is ice present?', 'O?', 'AMBIGUOUS_QUERY'),
    ('Using both images, is ice present?', 'O', 'AMBIGUOUS_QUERY'),
    ('Compute mean VV intensity', 'S', 'statistics'),
    ('How many valid pixels remain?', 'M', 'statistics'),
    ('Report NDWI', 'M', 'ndwi'),
    ('Show NDVI', 'M', 'ndvi'),
    ('Inspect resolution then show histogram','O','inspect+statistics'),
    ('Locate a bridge', 'O', 'grounding'),
    ('Suggest something', 'O', 'AMBIGUOUS_QUERY'),
    ('Download this scene', 'O', 'UNSUPPORTED_QUERY'),
]


@pytest.mark.parametrize('text,profile,label', CHALLENGE)
def test_challenge(text,profile,label):
    modalities=[dict(O='optical',S='sar',M='multispectral').get(c) for c in profile]
    steps,error=route(Query(question=text,image_ids=list(profile)),modalities)
    assert (error or '+'.join(s[0] for s in steps))==label


def test_confirmation_does_not_override_modality():
    q=Query(question='Using both images, is water present?',image_ids=['a','b'],
            fusion_task='binary',encoded_order_confirmed=True,prealigned=True)
    assert route(q,['optical','sar'])==([('optical_sar',q.question)],None)
    assert route(q,['optical','optical'])==([], 'AMBIGUOUS_QUERY')


def test_evidence_does_not_rewrite_direction():
    raw={'task':'change_vqa','answer':'yes'}
    result={'success':True,'prediction':{'prediction':raw,'question':'Increase or decrease?'}}
    assert assessment(result).startswith('Abstained')
    assert raw['answer']=='yes'
    raw['answer']='decreased'
    assert assessment(result).startswith('Uncalibrated')


def test_reject_inconsistent_sentinel_colors():
    bands=[SimpleNamespace(description=n,color=c,tags={}) for n,c in
           zip(['B02','B03','B04'],['red','green','blue'])]
    scene=SimpleNamespace(modality='multispectral',bands=bands,tags={'PLATFORM':'Sentinel-2'})
    with pytest.raises(PipelineError,match='Sentinel'):
        rgb_mapping(scene)


def test_per_owner_budget_and_content_length(tmp_path):
    a,b=[secrets.token_hex(24) for _ in range(2)]
    app=create_app(tmp_path/'users',secrets.token_bytes(32),
                   {hashlib.sha256(t.encode()).hexdigest():u for t,u in [(a,'alice'),(b,'bob')]})
    client=TestClient(app)
    def post(t):
        return client.post('/api/plans',json={},headers={'authorization':'Bearer '+t})
    assert client.post('/api/plans',headers={'content-length':'9'*5000}).status_code==411
    for _ in range(120):
        assert post(a).status_code==422
    assert post(a).status_code==429
    assert post(b).status_code==422


def test_means_measure_ordered_encoded_pixels_independently():
    from backend.app.ai.fusion import encoded_means
    pixels=[(bytes([1,42,255])*14400,{'role':'optical'}),
            (bytes([80,20,50])*14400,{'role':'sar'})]
    means=encoded_means(pixels)
    assert means=={'encoded_green_mean':'42.0','encoded_vv_mean':'80.0'}
    raw={'task':'optical_sar','answer':'high'}
    result={'success':True,'prediction':{'prediction':raw,'provenance':{'execution_environment':means}}}
    assert 'VV 80.0000' in assessment(result)
    assert raw['answer']=='high'
    with pytest.raises(PipelineError):
        encoded_means(pixels[::-1])


def test_distinct_ids_cannot_pass_off_duplicate_bytes_as_temporal(application, raster_bytes):
    _, client, headers = application
    ids = [upload(client, headers[0], raster_bytes) for _ in range(2)]
    assert ids[0] != ids[1]
    plan = client.post('/api/plans', headers=headers[0], json={
        'image_ids': ids, 'question': 'What changed between dates?'
    }).json()
    assert plan['status'] == 'blocked'
    assert plan['steps'][0]['error']['code'] == 'PAIR_INCOMPATIBLE'
    assert 'Identical' in plan['steps'][0]['error']['message']
    assert client.post('/api/plans/'+plan['plan_id']+'/submit', headers=headers[0]).status_code == 409
