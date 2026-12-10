"""Read-only replay against the real catalog; no publication or raw API logs."""
import json
from pathlib import Path
from radar.global_api import validate_report, verify_discoveries, public_report, source_status,SPECS
from radar.archive import reconcile, sources_of
from radar.identity import canonical_url
from radar.schema import validate_dataset

data=validate_dataset(json.loads(Path('site/data.json').read_text(encoding='utf-8')))
report=validate_report(json.loads(Path('/tmp/radar-global-api.json').read_text(encoding='utf-8')))
at=report['checked_at']
known=[s['url'] for x in data['items'] for s in sources_of(x)]
rows,checked=verify_discoveries(report,at[:10],known)
obs={canonical_url(x['url']):{'state':'confirmed'} for x in rows}
items,added,_=reconcile(data['items'],[],rows,obs,at,at[:10])
def ids(items):return {a for x in items for a in [x['id'],*x.get('alias_ids',[])]}
old_ids=ids(data['items']);new_ids=ids(items)
assert old_ids<=new_ids,'historical identity loss'
assert all(x['scope']=='global' and x['verified'] and ' · 발견: ' in x['source'] for x in rows)
p=public_report(report,checked,len(rows))
assert 'hints' not in p
trial={**data,'items':items,'added':added,'global_api_discovery':p,
       'results':data['results']+source_status(p,rows),
       'sources':data['sources']+[dict(name=n+' (API 발견용)',url=s[1],kind='json',group='글로벌·API 발견용') for n,s in SPECS.items()]}
validate_dataset(trial)
print(json.dumps({'existing_items':len(data['items']),'historical_ids':len(old_ids),'preserved_ids':len(old_ids&new_ids),
                  'candidate_urls':len({canonical_url(x['url']) for x in report['hints']}),'official_detail_checked':checked,
                  'official_verified':len(rows),'new_catalog_items':added,'raw_api_published':False,'GLOBAL_API_REPLAY_PASS':True},ensure_ascii=False))
