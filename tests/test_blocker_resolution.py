"""Local assurance tests. All database and authentication values are temporary."""
from contextlib import closing
import sqlite3
import subprocess
from unittest.mock import Mock
from types import SimpleNamespace

import pytest

from backend.app.local_sessions import COOKIE
from backend.app.geospatial.indices import validate_ndvi
from backend.app.pipeline.backup import snapshot, restore_copy
from backend.app.pipeline.files import PipelineError
from backend.app.pipeline.runner import worker_environment, proc_memory
from backend.app.service import Query, route, assessment
from test_application import application
from test_operations import environment, submit


def test_snapshot_recovers_signed_job_without_reverting_current_state(environment, tmp_path):
    state = environment[0].state
    submit(environment)
    archive = tmp_path / 'archive'
    receipt = snapshot(state, archive)
    assert receipt['size'] > 0
    submit(environment)
    restored = restore_copy(state, archive, tmp_path / 'restored')
    with closing(sqlite3.connect(restored)) as copy, state.transaction(read_only=True) as live:
        jobs = state.records(copy, 'job:')
        current = state.records(live, 'job:')
        assert len(jobs) == 1 and len(current) == 2 and jobs[0] in current
    with pytest.raises(FileExistsError):
        snapshot(state, archive)
    with pytest.raises(FileExistsError):
        restore_copy(state, archive, restored.parent)
    with pytest.raises(PipelineError):
        restore_copy(state, archive, state.control)


@pytest.mark.parametrize('name', ['state.sqlite3', 'snapshot.json'])
def test_corrupt_snapshot_never_restores(environment, tmp_path, name):
    state = environment[0].state
    archive = tmp_path / 'archive'
    snapshot(state, archive)
    with (archive / name).open('ab') as stream:
        stream.write(b'corrupt')
    with pytest.raises(PipelineError):
        restore_copy(state, archive, tmp_path / 'restored')
    assert not (tmp_path / 'restored').exists()


def test_snapshot_owner_binding(application, tmp_path):
    app, _, _ = application
    archive = tmp_path / 'archive'
    snapshot(app.state.service_for('alice').storage.state, archive)
    with pytest.raises(PipelineError):
        restore_copy(app.state.service_for('bob').storage.state, archive, tmp_path / 'other')


def test_worker_exit_without_proc_memory_counters():
    child = Mock(pid=1)
    assert proc_memory(child, 'State: Z') == 0
    child.wait.side_effect = subprocess.TimeoutExpired('worker', 0.05)
    with pytest.raises(PipelineError, match='memory counters'):
        proc_memory(child, 'State: R')


def test_worker_does_not_forward_private_configuration(monkeypatch):
    private = ('SATQUERY_CONFIG', 'PYTHONPATH', 'HF_TOKEN', 'KAGGLE_KEY', 'AWS_SECRET_ACCESS_KEY')
    for name in private:
        monkeypatch.setenv(name, 'fixture')
    monkeypatch.setenv('SATQUERY_DEVICE', 'cuda')
    env = worker_environment()
    assert not set(private).intersection(env)
    assert env['SATQUERY_DEVICE'] == 'cuda' and env['HF_HUB_OFFLINE'] == '1'


def test_single_authentication_authority(application):
    _, client, headers = application
    both = list(headers[0].items()) + list(headers[1].items())
    assert client.get('/api/status', headers=both).status_code == 400
    mixed = {'Authorization': '', 'Cookie': COOKIE + '=fixture'}
    assert client.get('/api/status', headers=mixed).status_code == 401
    double = {'Cookie': f'{COOKIE}=first; {COOKIE}=second'}
    assert client.get('/api/status', headers=double).status_code == 400


def test_malformed_bootstrap_never_echoes_ticket(application):
    _, client, _ = application
    response = client.post('/api/session/bootstrap', json={'ticket': ['private-sentinel']})
    assert response.status_code == 422 and 'private-sentinel' not in response.text


@pytest.mark.parametrize('prompt,inputs,expected', [
    ('Did the port grow?', ['optical'] * 2, ['change_vqa']),
    ('Did vegetation change and where?', ['optical'] * 2, ['change_vqa', 'change_detection']),
    ('Show changed pixels', ['optical'] * 2, ['change_detection']),
    ('Generate a change map', ['optical'] * 2, ['change_detection']),
    ('Outline the changed buildings', ['optical'] * 2, ['grounding']),
    ('Summarise the scene', ['optical'], ['vqa']),
    ('Summarise the terrain', ['sar'], ['sar_interpretation']),
    ('Localise the river', ['optical'], ['grounding']),
    ('Where are the football fields?', ['optical'], ['grounding']),
    ('Describe this SAR image', ['sar'], ['sar_interpretation']),
    ('Has bare ground increased?', ['optical'] * 2, ['change_vqa']),
    ('What is the largest change?', ['optical'] * 2, ['change_vqa']),
    ('Are these ground surfaces paved?', ['optical'], ['vqa']),
    ('Ground the terminal', ['optical'], ['grounding']),
    ('Where is the bus relative to the runway?', ['optical'], ['vqa']),
    ('Read metadata then provide a change map', ['optical'] * 2, ['inspect', 'change_detection']),
])
def test_extended_routing(prompt, inputs, expected):
    steps, error = route(Query(question=prompt, image_ids=['a', 'b'][:len(inputs)]), inputs)
    assert not error and [task for task, _ in steps] == expected


def test_future_event_refuses_without_scheduling_any_steps():
    query = Query(question='When will this port close?', image_ids=['a'])
    assert route(query, ['optical']) == ([], 'UNSUPPORTED_QUERY')


@pytest.mark.parametrize('kind,visible', [('ndvi','B04'), ('ndwi','B03')])
def test_indices_honor_band_order_and_reject_contradictory_metadata(kind, visible):
    bands = [SimpleNamespace(description=b, tags={}, dtype='uint16', unit='1',
                             scale=0.0001, offset=0) for b in ('B08', visible)]
    meta = SimpleNamespace(modality='multispectral', bands=bands,
                           tags={'RADIOMETRIC_UNIT':'surface_reflectance',
                                 'CALIBRATION_REFERENCE':'fixture'})
    assert validate_ndvi(meta, kind) == [2, 1]
    bands[1].tags['BAND_NAME'] = 'B11'
    with pytest.raises(PipelineError, match='band identities'):
        validate_ndvi(meta, kind)
    bands[1].tags.clear()
    bands[0].unit = 'dB'
    with pytest.raises(PipelineError, match='units'):
        validate_ndvi(meta, kind)
    bands[0].unit = None
    bands[0].scale = 0
    with pytest.raises(PipelineError, match='scaling'):
        validate_ndvi(meta, kind)


@pytest.mark.parametrize('task,answer,warning', [
    ('vqa', 'The scene covers 70 hectares.', 'Abstained'),
    ('vqa', 'This is winter.', 'Abstained'),
    ('sar_interpretation', 'a water body', 'unreliable'),
])
def test_assessment_flags_claim_without_changing_prediction(task, answer, warning):
    raw = dict(task=task, answer=answer)
    assert warning in assessment(dict(success=True, prediction=dict(prediction=raw)))
    assert raw['answer'] == answer
