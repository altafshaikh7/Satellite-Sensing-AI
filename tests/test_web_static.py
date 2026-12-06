from pathlib import Path
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.app.web_static import ExportedFrontend


def test_exported_flight_mapping_and_containment(tmp_path):
    target=tmp_path/'analysis/optical/__next.analysis/optical/__PAGE__.txt'
    target.parent.mkdir(parents=True);target.write_text('flight-payload')
    (tmp_path/'index.html').write_text('homepage')
    a=FastAPI();a.mount('/',ExportedFrontend(tmp_path))
    with TestClient(a) as c:
        r=c.get('/analysis/optical/__next.analysis.optical.__PAGE__.txt?_rsc=test')
        assert r.status_code==200 and r.text=='flight-payload'
        assert r.headers['content-type'].startswith('text/x-component')
        for path in ['/models/__next.missing.__PAGE__.txt','/analysis/optical/__next...secrets.txt','/%2e%2e/secrets/local.json']:
            assert c.get(path).status_code==404


def test_all_actual_export_segment_aliases():
    root=Path(__file__).resolve().parents[1]/'apps/web/out'
    if not root.is_dir():pytest.skip('Requires the production frontend export')
    frontend=ExportedFrontend(root);assert len(frontend.flight)>19
    a=FastAPI();a.mount('/',frontend)
    with TestClient(a) as c:
        for alias,target in frontend.flight.items():
            r=c.get('/'+alias+'?_rsc=test')
            assert r.status_code==200,alias
            assert r.content==(root/target).read_bytes()
            assert r.headers['content-type'].startswith('text/x-component')
