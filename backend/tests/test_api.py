from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)

def test_health(): assert client.get('/api/health').json()=={'status':'ok'}

def test_analyze_upload():
    files=[('files',('A.cob',b'PROGRAM-ID. A. CALL "B".','text/plain')),('files',('B.cob',b'PROGRAM-ID. B.','text/plain'))]
    response=client.post('/api/analyze',files=files)
    assert response.status_code==200
    assert response.json()['analysis']['metrics']['resolved_calls']==1
