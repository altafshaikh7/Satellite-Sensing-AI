"""An export with Vercel aliases must still work with the local launcher."""
import pytest
from fastapi.testclient import TestClient
from backend.app.web_static import ExportedFrontend


def test_identical_flight_copy_and_conflict(tmp_path):
    nested = tmp_path / 'models/__next.models/__PAGE__.txt'
    nested.parent.mkdir(parents=True)
    nested.write_bytes(b'flight')
    alias = tmp_path / 'models/__next.models.__PAGE__.txt'
    alias.write_bytes(nested.read_bytes())
    # StaticFiles is an HTTP mount. FastAPI handles the application's lifespan.
    client = TestClient(ExportedFrontend(tmp_path))
    response = client.get('/models/__next.models.__PAGE__.txt')
    assert response.status_code == 200
    assert response.content == nested.read_bytes()
    assert response.headers['content-type'].startswith('text/x-component')
    alias.write_bytes(b'different')
    with pytest.raises(ValueError, match='Ambiguous'):
        ExportedFrontend(tmp_path)


def test_two_nested_segments_are_still_ambiguous(tmp_path):
    for relative in ['__next.a/b/c.txt', '__next.a.b/c.txt']:
        file = tmp_path / relative
        file.parent.mkdir(parents=True)
        file.write_bytes(b'same')
    with pytest.raises(ValueError, match='Ambiguous'):
        ExportedFrontend(tmp_path)
