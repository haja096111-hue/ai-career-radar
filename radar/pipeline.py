"""Incremental collection orchestration. Never overwrite a catalog with a single discovery list."""
import json, os, datetime as dt
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from .config import SEEDS
from .sources import SITES as SOURCES
from .source_types import descriptor
from .parser import Page, parse_detail, now, ident
from .identity import dedup_key
from .adapter import collect
from .global_collector import collect_global
from .archive import reconcile, sources_of
from .schema import validate_dataset, atomic_write

ROOT=Path(__file__).resolve().parents[1]

def selftest():
    p=Page();p.feed('<h1>AI 그림 공모전</h1><p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 대한민국 국민 누구나, 개인 또는 팀</p><p>시상내역</p>')
    assert parse_detail(p,'AI 그림 공모전','test','https://example.org','2026-12-03')
    assert not parse_detail(p,'AI 그림 공모전','test','https://example.org','2026-12-21')
    assert not parse_detail(p,'AI 그림 공모전 수상자 발표','test','https://example.org','2026-12-03')
    p=Page();p.feed('<p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 대학생만</p>')
    assert not parse_detail(p,'AI 그림 공모전','test','https://example.org','2026-12-03')

def load_recovery(path):
    if not path or not Path(path).exists():return []
    obj=json.loads(Path(path).read_text(encoding='utf-8'))
    return [x for x in obj.get('items',[]) if x.get('verified') is True]

def known_items(items,today):
    # Recent closed notices are revisited for extensions. Older history remains stored.
    cutoff=(dt.date.fromisoformat(today)-dt.timedelta(days=7)).isoformat()
    selected=[x for x in items if x['deadline']>=cutoff]
    selected.sort(key=lambda x:(x.get('status') in ('cancelled','restricted','closed_explicit'),x['deadline']<today,x.get('last_seen') or '',x['deadline']))
    return [dict(url=s['url'],title=x['title']) for x in selected for s in sources_of(x)]

def main(path=None,recovery_path=None):
    selftest()
    t=now().isoformat(timespec='seconds');today=t[:10]
    production=path is None
    path=Path(path) if path is not None else ROOT/'site/data.json'
    old=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'items':[],'sources':[],'results':[],'added':0}
    validate_dataset(old)
    previous=old['items']
    recovery=load_recovery(recovery_path or (ROOT/'radar/recovery/phase01.json' if production else None))
    # Historical seed entries are evidence of prior manual discovery, not fresh network checks.
    seeds=[dict(x,id=ident(x['title']),verified=True,prize='',verification='수동 공고 확인 2026-12-03',first_seen='2026-12-03T00:00:00+09:00',last_seen='2026-12-03T00:00:00+09:00') for x in SEEDS] if production else []
    recovery=recovery+seeds
    manual=load_recovery(ROOT/'radar/recovery/global_reviewed.json') if production or recovery_path else []
    recovery=recovery+manual
    known=known_items(previous+recovery,today)
    # Revisit pending URLs even when absent from the latest listing.
    known.extend({'url':x['url'],'title':x['title']} for x in old.get('global_reviews',[]))
    found=[];results=[];observations={};global_reviews=[]
    specs=[descriptor(s) for s in SOURCES]
    def run(spec):
        try:return (collect_global if spec.global_kind else collect)(spec,today,known)
        except Exception as exc:return ({'name':spec.name,'ok':False,'count':0,'status':'failed','error':str(exc)[:180]},[])
    with ThreadPoolExecutor(max_workers=5) as pool:
        for result,rows in pool.map(run,specs):
            obs=result.get('observations',{})
            observations.update(obs)
            global_reviews.extend(result.get('review_candidates',[]))
            result={k:v for k,v in result.items() if k not in ('observations','review_candidates')}
            results.append(result);found.extend(rows)
    official=old.get('official_apis')
    api_path=os.environ.get('RADAR_OFFICIAL_REPORT') if production else None
    if api_path:
        from .official_runtime import validate_report,verify_candidates,public_report
        try:
            report=validate_report(json.loads(Path(api_path).read_text(encoding='utf-8')))
            verified,api_obs,checked=verify_candidates(report,today)
            candidate_report=public_report(report,official,verified,checked)
            observations.update(api_obs);found.extend(verified);official=candidate_report
            print('Official API candidates:',len(official['candidates']),'detail checked:',checked,'verified notices:',len(verified),flush=True)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            print('Official API handoff unavailable:',type(exc).__name__,'; preserving prior report',flush=True)
            if official is not None:official=dict(official,stale=True)
    # Aggregators discover only; no raw listing enters the catalog.
    global_api=old.get('global_api_discovery')
    api_sources=[]
    global_path=os.environ.get('RADAR_GLOBAL_API_REPORT') if production else None
    if global_path:
        from .global_api import validate_report as validate_global_api, verify_discoveries, public_report as global_public, source_status, SPECS
        try:
            report=validate_global_api(json.loads(Path(global_path).read_text(encoding='utf-8')))
            known_urls=[s['url'] for x in previous+recovery+found for s in sources_of(x)]
            verified,checked=verify_discoveries(report,today,known_urls)
            found.extend(verified)
            from .identity import canonical_url
            observations.update({canonical_url(x['url']):{'state':'confirmed'} for x in verified})
            global_api=global_public(report,checked,len(verified))
            results.extend(source_status(global_api,verified))
            api_sources=[dict(name=name+' (API 발견용)',url=spec[1],kind='json',group='글로벌·API 발견용') for name,spec in SPECS.items()]
            print('Global API discoveries: official detail checked:',checked,'verified:',len(verified),flush=True)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            print('Global API handoff unavailable:',type(exc).__name__,'; preserving prior report',flush=True)
            if global_api is not None:global_api=dict(global_api,stale=True)
    items,added,restored=reconcile(previous,recovery,found,observations,t,today)
    from .data_quality import apply_quality_holds,audit_quality
    apply_quality_holds(items,t)
    quality=audit_quality(items,previous)
    print('Catalog quality audit:',json.dumps(quality),flush=True)
    counts={s:sum(x['status']==s for x in items) for s in ('open','upcoming','closed','cancelled','closed_explicit','restricted')}
    counts['unconfirmed']=sum(x.get('freshness')!='confirmed' for x in items if x['status']=='open')
    data=dict(schema_version=2,items=items,updated=t,last_success=t if any(x.get('confirmed',x['count'])>0 or x.get('status')=='no_matching' for x in results) else old.get('last_success'),added=added,restored=restored,counts=counts,results=results,sources=[dict(name=s.name,url=s.url,kind=s.kind,group=s.group) for s in specs])
    data['sources'].extend(api_sources)
    if global_api is not None:data['global_api_discovery']=global_api
    data['data_quality']=quality
    if official is not None:data['official_apis']=official
    data['source_candidates']=[]
    for registry in (ROOT/'radar/domestic_candidates.json',ROOT/'radar/global_candidates.json'):
        if registry.exists():data['source_candidates'].extend(json.loads(registry.read_text(encoding='utf-8')))
    # Keep pending discoveries on outages, but remove them when validated.
    pending={x['url']:x for x in old.get('global_reviews',[])}
    pending.update({x['url']:dict(x,last_checked=t) for x in global_reviews})
    for x in found:
        if x.get('scope')=='global':pending.pop(x['url'],None)
    for x in items:
        if x.get('verification_method')=='manual' and x.get('review_expires_at','')>t and x['status'] not in ('cancelled','restricted','closed_explicit'):
            pending.pop(x['url'],None)
    data['global_reviews']=list(pending.values())
    # Fail closed if an existing canonical or alias ID would disappear.
    expected={a for x in previous for a in [x['id'],*x.get('alias_ids',[])]}
    actual={a for x in items for a in [x['id'],*x.get('alias_ids',[])]}
    if not expected<=actual:raise ValueError('historical identity loss; refusing to publish')
    validate_dataset(data)
    atomic_write(path,data)
    print(f'{len(items)} archived; {counts["open"]} open ({counts["unconfirmed"]} recheck pending); {added} new; {restored} restored; {sum(r["ok"] for r in results)}/{len(results)} sources accessible')
