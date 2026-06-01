# PROMPT: Create tests for queue spike and health endpoint for the store intelligence API.
# CHANGES MADE: Kept assertions stable and focused on structured response shape.
from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)

def test_health_shape():
    r=client.get('/health')
    assert r.status_code==200
    assert 'status' in r.json()

def test_anomaly_shape():
    r=client.get('/stores/STORE_BLR_002/anomalies')
    assert r.status_code==200
    assert 'active_anomalies' in r.json()
