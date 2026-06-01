import json, logging, time, uuid
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from .models import IngestRequest
from .db import conn

logging.basicConfig(level=logging.INFO, format='%(message)s')
log=logging.getLogger("store-intel")
app=FastAPI(title="Store Intelligence API", version="1.0")

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start=time.perf_counter(); trace_id=request.headers.get("x-trace-id", str(uuid.uuid4()))
    try:
        response=await call_next(request)
        return response
    finally:
        latency=round((time.perf_counter()-start)*1000,2)
        log.info(json.dumps({"trace_id":trace_id,"endpoint":request.url.path,"latency_ms":latency,"status_code":locals().get('response',None).status_code if 'response' in locals() else 500}))

@app.exception_handler(RuntimeError)
async def db_error(_, exc):
    return JSONResponse(status_code=503, content={"error":"SERVICE_UNAVAILABLE","detail":str(exc)})

@app.post("/events/ingest")
def ingest(payload: IngestRequest):
    inserted=duplicates=0; errors=[]
    with conn() as c:
        for i,e in enumerate(payload.events):
            try:
                cur=c.execute("""INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (e.event_id,e.store_id,e.camera_id,e.visitor_id,e.event_type.value,e.timestamp.isoformat(),e.zone_id,e.dwell_ms,int(e.is_staff),e.confidence,e.metadata.model_dump_json()))
                if cur.rowcount: inserted+=1
                else: duplicates+=1
            except Exception as ex:
                errors.append({"index":i,"event_id":getattr(e,'event_id',None),"error":str(ex)})
    return {"accepted":inserted,"duplicates":duplicates,"errors":errors}

def rows(store_id):
    with conn() as c:
        return c.execute("SELECT * FROM events WHERE store_id=? ORDER BY timestamp",(store_id,)).fetchall()

def customer(rows): return [r for r in rows if not r['is_staff']]

def sessions(rows):
    out={}
    for r in customer(rows): out.setdefault(r['visitor_id'],[]).append(r)
    return out

@app.get("/stores/{store_id}/metrics")
def metrics(store_id: str):
    rs=customer(rows(store_id)); ss=sessions(rs)
    visitors=len([v for v,evs in ss.items() if any(e['event_type'] in ('ENTRY','REENTRY') for e in evs)])
    purchasers=len([v for v,evs in ss.items() if any(e['event_type']=='BILLING_QUEUE_JOIN' for e in evs) and not any(e['event_type']=='BILLING_QUEUE_ABANDON' for e in evs)])
    dwell={}
    for r in rs:
        if r['event_type']=='ZONE_DWELL' and r['zone_id']:
            dwell.setdefault(r['zone_id'],[]).append(r['dwell_ms'])
    latest_q=0
    for r in rs:
        if r['event_type']=='BILLING_QUEUE_JOIN':
            latest_q=max(latest_q,(json.loads(r['metadata_json']).get('queue_depth') or 0))
    abandons=sum(1 for r in rs if r['event_type']=='BILLING_QUEUE_ABANDON')
    joins=sum(1 for r in rs if r['event_type']=='BILLING_QUEUE_JOIN')
    return {"store_id":store_id,"unique_visitors":visitors,"conversion_rate":round(purchasers/visitors,4) if visitors else 0,
            "avg_dwell_ms_per_zone":{z:round(sum(v)/len(v),2) for z,v in dwell.items()},"queue_depth":latest_q,
            "abandonment_rate":round(abandons/joins,4) if joins else 0}

@app.get("/stores/{store_id}/funnel")
def funnel(store_id: str):
    ss=sessions(rows(store_id)); total=max(len(ss),1)
    counts={"entry":0,"zone_visit":0,"billing_queue":0,"purchase":0}
    for evs in ss.values():
        types={e['event_type'] for e in evs}
        if types & {"ENTRY","REENTRY"}: counts['entry']+=1
        if types & {"ZONE_ENTER","ZONE_DWELL"}: counts['zone_visit']+=1
        if "BILLING_QUEUE_JOIN" in types: counts['billing_queue']+=1
        if "BILLING_QUEUE_JOIN" in types and "BILLING_QUEUE_ABANDON" not in types: counts['purchase']+=1
    return {"store_id":store_id,"stages":[{"stage":k,"count":v,"dropoff_pct":round((1-v/total)*100,2)} for k,v in counts.items()]}

@app.get("/stores/{store_id}/heatmap")
def heatmap(store_id: str):
    rs=customer(rows(store_id)); ss=sessions(rs); zones={}
    for r in rs:
        if r['zone_id']:
            z=zones.setdefault(r['zone_id'],{"visits":set(),"dwell":[]})
            z['visits'].add(r['visitor_id'])
            if r['event_type']=='ZONE_DWELL': z['dwell'].append(r['dwell_ms'])
    mx=max([len(v['visits']) for v in zones.values()] or [1])
    return {"store_id":store_id,"data_confidence":"LOW" if len(ss)<20 else "HIGH","zones":[{"zone_id":z,"visit_frequency":len(v['visits']),"avg_dwell_ms":round(sum(v['dwell'])/len(v['dwell']),2) if v['dwell'] else 0,"score":round(len(v['visits'])/mx*100,2)} for z,v in zones.items()]}

@app.get("/stores/{store_id}/anomalies")
def anomalies(store_id: str):
    m=metrics(store_id); out=[]
    if m['queue_depth']>=5: out.append({"type":"BILLING_QUEUE_SPIKE","severity":"WARN","suggested_action":"Open another billing counter or assign staff to checkout."})
    if m['conversion_rate']<0.15 and m['unique_visitors']>=10: out.append({"type":"CONVERSION_DROP","severity":"WARN","suggested_action":"Review floor assistance and billing wait time."})
    for z,d in m['avg_dwell_ms_per_zone'].items():
        if d==0: out.append({"type":"DEAD_ZONE","severity":"INFO","zone_id":z,"suggested_action":"Check visibility and product placement."})
    return {"store_id":store_id,"active_anomalies":out}

@app.get("/health")
def health():
    now=datetime.now(timezone.utc); stores={}
    with conn() as c:
        for r in c.execute("SELECT store_id, max(timestamp) ts FROM events GROUP BY store_id"):
            ts=datetime.fromisoformat(r['ts']); lag=(now-ts).total_seconds()/60
            stores[r['store_id']]={"last_event_timestamp":r['ts'],"status":"STALE_FEED" if lag>10 else "OK"}
    return {"status":"OK","stores":stores}
