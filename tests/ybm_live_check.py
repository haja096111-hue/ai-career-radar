"""Actual official source gate: no fixture fallback or publish."""
import json
from pathlib import Path
from radar.ybm_notice import URL,TITLE,SOURCE,inspect
from radar.network import Client
from radar.source_types import html_page
from radar.archive import reconcile
from radar.data_quality import audit_quality
from radar.parser import now
from radar.schema import validate_dataset
t=now().isoformat(timespec='seconds')
raw,enc,actual=Client(URL,budget=35,attempts=1).get(URL)
row,obs=inspect(html_page(raw,enc),TITLE,SOURCE,actual,t[:10])
assert row is not None,obs
d=json.loads(Path('/tmp/production-data.json').read_text())
rows,added,_=reconcile(d['items'],[],[row],{},t,t[:10])
validate_dataset(dict(d,items=rows))
x=next(x for x in rows if x['id']=='977e198905285e1ff8465078')
assert x['url']==URL and x['freshness']=='confirmed' and added==0
print('YBM official live PASS:',json.dumps({'id':x['id'],'start':x['start'],'deadline':x['deadline'],'source':x['url'],'freshness':x['freshness'],'audit':audit_quality(rows,d['items'])},ensure_ascii=False))
