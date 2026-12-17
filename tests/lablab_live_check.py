from radar.global_sources import GLOBAL
from radar.global_collector import collect_global,event_url
from radar.network import Client
from radar.source_types import html_page
from radar.archive import reconcile
from radar.schema import validate_dataset
from radar.parser import now
from pathlib import Path
import json
s=next(x for x in GLOBAL if x.name=='lablab.build')
t=now().isoformat(timespec='seconds')
p=Path('site/data.json');before=p.read_bytes();old=json.loads(before)
raw,enc,actual=Client(s.url,budget=30).get(s.url,limit=6000000)
page=html_page(raw,enc)
links={event_url(s,actual,h) for h,label in page.links}-{None}
assert links,'no live event links'
r,found=collect_global(s,t[:10])
rows,added,_=reconcile(old['items'],[],found,r.get('observations',{}),t,t[:10])
validate_dataset(dict(old,items=rows))
ids=lambda a:{i for x in a for i in [x['id'],*x.get('alias_ids',[])]}
assert ids(old['items'])<=ids(rows) and p.read_bytes()==before
print('lablab live links',len(links),'status',r['status'],'accepted',len(found),'review',len(r.get('review_candidates',[])),'historical IDs',len(ids(old['items'])),flush=True)
assert r['ok'] and found,'no newly verified opportunity; do not publish'
