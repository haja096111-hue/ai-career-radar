"""Read-only live gate for each newly proposed source; no publication."""
from radar.domestic import PHASE14_BOARDS
from radar.adapter import safe_link,collect
from radar.network import Client
from radar.source_types import html_page
from radar.parser import now
from radar.archive import reconcile
from radar.schema import validate_dataset
from pathlib import Path
import json

source=Path('site/data.json')
before=source.read_bytes()
old=json.loads(before)
t=now().isoformat(timespec='seconds')
found=[]; observations={}; failures=[]
for s in PHASE14_BOARDS:
    try:
        raw,enc,url=Client(s.url,budget=35).get(s.url)
        page=html_page(raw,enc)
        pairs=page.links
        if s.name=='강원도 공식 고시공고':
            from radar.gangwon_board import gangwon_links
            pairs=pairs+gangwon_links(raw,enc)
        links={safe_link(url,h,s,True) for h,label in pairs}-{None}
        assert links,'no actual detail links'
        # Verify a real linked page is accessible, not merely an indexed address.
        detail=sorted(links)[0]
        raw,enc,actual=Client(s.url,budget=35).get(detail)
        assert safe_link(s.url,actual,s,True),'unexpected detail redirect'
        detail_page=html_page(raw,enc)
        assert detail_page.lines(),'empty detail'
        if s.name=='강원도 공식 고시공고':
            from radar.identity import normalize_title
            titles=[normalize_title(label) for h,label in pairs if safe_link(url,h,s,True)==detail]
            body=normalize_title(' '.join(detail_page.lines()))
            assert any(len(title)>=8 and title in body for title in titles),'detail title mismatch'
        result,rows=collect(s,t[:10])
        print(s.name,'detail_links',len(links),'status',result['status'],'accepted',len(rows),flush=True)
        if result['status'] not in ('ok','no_matching','partial'):failures.append(s.name)
        found.extend(rows);observations.update(result.get('observations',{}))
    except Exception as exc:
        print(s.name,'FAILED',type(exc).__name__,str(exc)[:160],flush=True)
        failures.append(s.name)
items,added,_=reconcile(old['items'],[],found,observations,t,t[:10])
validate_dataset(dict(old,items=items))
ids=lambda rows:{i for x in rows for i in [x['id'],*x.get('alias_ids',[])]}
assert ids(old['items'])<=ids(items),'historical ID loss'
assert source.read_bytes()==before,'production snapshot changed'
print('Phase14 preservation',len(ids(old['items'])),'added',added,'failed',failures,flush=True)
assert not failures,'one or more new official boards not accessible'
