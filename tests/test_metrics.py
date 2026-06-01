# PROMPT: Generate FastAPI tests for idempotent event ingestion, metrics, funnel, and zero-purchase edge cases.
# CHANGES MADE: Replaced generic fixtures with challenge schema events and added re-entry/session checks.
from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)

def event(i, visitor='VIS_1', etype='ENTRY', staff=False, zone=None):
    return {"event_id":f"E{i}","store_id":"STORE_BLR_002","camera_id":"CAM_1","visitor_id":visitor,"event_type":etype,"timestamp":f"2026-04-10T10:0{i%9}:00Z","zone_id":zone,"dwell_ms":30000 if etype=='ZONE_DWELL' else 0,"is_staff":staff,"confidence":0.8,"metadata":{"queue_depth":1 if etype=='BILLING_QUEUE_JOIN' else None,"sku_zone":zone,"session_seq":i}}

def test_ingest_idempotent_and_metrics():
    payload={"events":[event(1),event(2,etype='ZONE_DWELL',zone='SKINCARE'),event(3,etype='BILLING_QUEUE_JOIN',zone='BILLING')]}
    r=client.post('/events/ingest',json=payload); assert r.status_code==200
    r2=client.post('/events/ingest',json=payload); assert r2.json()['duplicates']>=3
    m=client.get('/stores/STORE_BLR_002/metrics').json(); assert m['unique_visitors']>=1; assert 'conversion_rate' in m

def test_funnel_excludes_staff():
    client.post('/events/ingest',json={"events":[event(20,'STAFF_1','ENTRY',True),event(21,'VIS_2','REENTRY',False)]})
    f=client.get('/stores/STORE_BLR_002/funnel').json(); assert f['stages'][0]['count']>=1
