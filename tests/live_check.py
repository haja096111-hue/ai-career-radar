"""Read-only live integration: collect to temp path and verify historical identity preservation."""
import json,shutil,tempfile
from pathlib import Path
from radar.pipeline import main
from radar.schema import validate_dataset
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'site/data.json'
recovery=ROOT/'radar/recovery/phase01.json'
before=source.read_bytes()
old=json.loads(before)
back=json.loads(recovery.read_text(encoding='utf-8'))
with tempfile.TemporaryDirectory() as td:
    target=Path(td)/'data.json'
    shutil.copyfile(source,target)
    main(target,recovery)
    new=json.loads(target.read_text(encoding='utf-8'))
    validate_dataset(new)
    expected={a for x in old['items']+back['items'] for a in [x['id'],*x.get('alias_ids',[])]}
    represented={a for x in new['items'] for a in [x['id'],*x['alias_ids']]}
    assert expected<=represented, f'missing historical IDs: {expected-represented}'
    assert source.read_bytes()==before,'production snapshot was altered by test'
    assert any(x.get('ok') and x['count']>0 for x in new['results']),'no live notice successfully parsed'
    from radar.domestic import DOMESTIC
    domestic_names={s.name for s in DOMESTIC}
    domestic_hits=[r for r in new['results'] if r['name'] in domestic_names and r['count']>0]
    assert domestic_hits,'no new domestic source returned a validated notice'
    print('Domestic live hits:',[(r['name'],r['count']) for r in domestic_hits])
    from radar.global_sources import GLOBAL
    global_names={s.name for s in GLOBAL}
    global_hits=[r for r in new['results'] if r['name'] in global_names and r['count']>0]
    print('Global live hits:',[(r['name'],r['count']) for r in global_hits])
    print('Global review candidates:',len(new.get('global_reviews',[])))
    if any(r['name'] in global_names for r in new['results']):
        manual_verified=[x for x in new['items'] if x.get('scope')=='global' and x.get('verification_method')=='manual' and x.get('review_expires_at','')>new['updated'] and x['status']=='open']
        print('Official rules separately reviewed:',[(x['title'],x['reviewed_at']) for x in manual_verified])
        assert global_hits or manual_verified, 'no verified international opportunity (review queue alone is insufficient)'
    if 'phase05' in __import__('os').environ.get('GITHUB_REF',''):
        enriched=[x for x in new['items'] if x.get('notice_details') and x.get('last_verified_at')==new['updated']]
        assert enriched,'no actual notice detail evidence collected'
        print('Live detail evidence:',len(enriched),'notices;',sum(len(x['notice_details']) for x in enriched),'fields')
        for x in enriched[:5]:print('Detail fields:',x['title'],sorted(x['notice_details']))
    print(f'Live integration PASS: {len(expected)} historical IDs preserved; {len(new["items"])} unique records; {new["restored"]} restored')
    for r in new['results']:print(r['name'],r['status'],r['count'],r['error'])
    for x in new.get('global_reviews',[]):print('International review:',x['source'],x['title'],x['reason'])
    (ROOT/'live-check.json').write_text(json.dumps(new,ensure_ascii=False,indent=2),encoding='utf-8')
