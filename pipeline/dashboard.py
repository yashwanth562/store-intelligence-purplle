import time, argparse, requests
from rich.live import Live
from rich.table import Table
p=argparse.ArgumentParser(); p.add_argument('--store-id',default='STORE_BLR_002'); p.add_argument('--api',default='http://localhost:8000')
a=p.parse_args()
def table():
    m=requests.get(f"{a.api}/stores/{a.store_id}/metrics",timeout=5).json(); t=Table(title=f"Live Store Metrics: {a.store_id}")
    t.add_column('Metric'); t.add_column('Value')
    for k,v in m.items(): t.add_row(k, str(v))
    return t
with Live(table(), refresh_per_second=1) as live:
    while True:
        live.update(table()); time.sleep(2)
