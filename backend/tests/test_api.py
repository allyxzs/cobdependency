from fastapi.testclient import TestClient

from app import __version__
from app.main import app

client = TestClient(app)


def _analyze(files):
    return client.post('/api/analyze', files=[
        ('files', (name, body.encode(), 'text/plain')) for name, body in files])


def test_health_reports_version():
    assert client.get('/api/health').json() == {
        'status': 'ok', 'version': __version__}


def test_analyze_upload_returns_id():
    response = _analyze([('A.cob', 'PROGRAM-ID. A. CALL "B".'),
                         ('B.cob', 'PROGRAM-ID. B.')])
    assert response.status_code == 200
    body = response.json()
    assert body['analysis']['metrics']['resolved_calls'] == 1
    assert body['analysis_id']


def test_sessions_do_not_overwrite_each_other():
    first = _analyze([('A.cob', "PROGRAM-ID. A. CALL 'B'."),
                      ('B.cob', 'PROGRAM-ID. B.')]).json()
    _analyze([('X.cob', "PROGRAM-ID. X. CALL 'Y'."),
              ('Y.cob', 'PROGRAM-ID. Y.')])
    impact = client.post(
        f"/api/impact/B?analysis_id={first['analysis_id']}")
    assert impact.status_code == 200
    assert impact.json()['affected'] == ['A']


def test_impact_unknown_target_and_analysis():
    body = _analyze([('A.cob', 'PROGRAM-ID. A.')]).json()
    assert client.post(
        f"/api/impact/NOPE?analysis_id={body['analysis_id']}").status_code == 404
    assert client.post('/api/impact/A?analysis_id=inexistente').status_code == 404


def test_rejects_bad_extension_and_duplicates():
    assert _analyze([('A.exe', 'PROGRAM-ID. A.')]).status_code == 400
    dup = client.post('/api/analyze', files=[
        ('files', ('A.cob', b'PROGRAM-ID. A.', 'text/plain')),
        ('files', ('A.cob', b'PROGRAM-ID. A.', 'text/plain'))])
    assert dup.status_code == 400


def test_export_dot_and_bad_format():
    body = _analyze([('A.cob', "PROGRAM-ID. A. CALL 'B'."),
                     ('B.cob', 'PROGRAM-ID. B.')]).json()
    dot = client.post(f"/api/export/dot?analysis_id={body['analysis_id']}")
    assert dot.status_code == 200
    assert 'digraph CobDependency' in dot.text
    assert '"A" -> "B"' in dot.text
    assert client.post('/api/export/xyz').status_code == 400
