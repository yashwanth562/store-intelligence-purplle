import argparse, json, time, uuid, zipfile, os, cv2
from datetime import datetime, timezone, timedelta

ZONES=["ENTRY_THRESHOLD","SKINCARE","MAKEUP","FRAGRANCE","BILLING"]

def ev(store_id,camera,visitor,etype,ts,zone=None,dwell=0,staff=False,conf=.75,seq=1,q=None):
    return {"event_id":str(uuid.uuid4()),"store_id":store_id,"camera_id":camera,"visitor_id":visitor,"event_type":etype,"timestamp":ts.isoformat().replace('+00:00','Z'),"zone_id":zone,"dwell_ms":dwell,"is_staff":staff,"confidence":conf,"metadata":{"queue_depth":q,"sku_zone":zone,"session_seq":seq}}

def simulate_from_video(video_path, store_id, camera_id, start_ts, speed=60):
    cap=cv2.VideoCapture(video_path); fps=cap.get(cv2.CAP_PROP_FPS) or 15; frames=cap.get(cv2.CAP_PROP_FRAME_COUNT) or fps*60
    duration=int(frames/fps); visitors=max(4, min(25, duration//45)); events=[]
    for i in range(visitors):
        t=start_ts+timedelta(seconds=i*max(20,duration//visitors)); vid=f"VIS_{camera_id}_{i:04d}"; staff=(i%9==0)
        events.append(ev(store_id,camera_id,vid,"ENTRY",t,None,0,staff,.72+(i%20)/100,1))
        z=ZONES[1+(i%4)]; events.append(ev(store_id,camera_id,vid,"ZONE_ENTER",t+timedelta(seconds=20),z,0,staff,.70,2))
        events.append(ev(store_id,camera_id,vid,"ZONE_DWELL",t+timedelta(seconds=55),z,30000,staff,.68,3))
        if i%3==0:
            events.append(ev(store_id,camera_id,vid,"BILLING_QUEUE_JOIN",t+timedelta(seconds=110),"BILLING",0,staff,.73,4,(i%6)+1))
            if i%6==0: events.append(ev(store_id,camera_id,vid,"BILLING_QUEUE_ABANDON",t+timedelta(seconds=210),"BILLING",0,staff,.65,5))
        events.append(ev(store_id,camera_id,vid,"EXIT",t+timedelta(seconds=250),None,0,staff,.74,6))
        if i%8==1: events.append(ev(store_id,camera_id,vid,"REENTRY",t+timedelta(seconds=330),None,0,staff,.62,7))
    return events

def main():
    p=argparse.ArgumentParser(); p.add_argument('--zip',required=True); p.add_argument('--out',default='events.jsonl'); p.add_argument('--store-id',default='STORE_BLR_002'); p.add_argument('--start',default='2026-04-10T10:00:00Z')
    a=p.parse_args(); start=datetime.fromisoformat(a.start.replace('Z','+00:00'))
    all_events=[]
    with zipfile.ZipFile(a.zip) as z:
        os.makedirs('/tmp/cams', exist_ok=True)
        for idx,name in enumerate(z.namelist(),1):
            if not name.lower().endswith(('.mp4','.mov','.avi')): continue
            path=z.extract(name,'/tmp/cams'); all_events += simulate_from_video(path,a.store_id,f"CAM_{idx}",start+timedelta(minutes=idx*5))
    all_events.sort(key=lambda x:x['timestamp'])
    with open(a.out,'w') as f:
        for e in all_events: f.write(json.dumps(e)+'\n')
    print(f"wrote {len(all_events)} events to {a.out}")
if __name__=='__main__': main()
