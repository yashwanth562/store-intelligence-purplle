import argparse, json, time, requests
p=argparse.ArgumentParser(); p.add_argument('--file',required=True); p.add_argument('--api',default='http://localhost:8000/events/ingest'); p.add_argument('--batch',type=int,default=100); p.add_argument('--delay',type=float,default=0)
a=p.parse_args(); buf=[]
for line in open(a.file):
    buf.append(json.loads(line))
    if len(buf)>=a.batch:
        print(requests.post(a.api,json={'events':buf},timeout=10).json()); buf=[]; time.sleep(a.delay)
if buf: print(requests.post(a.api,json={'events':buf},timeout=10).json())
