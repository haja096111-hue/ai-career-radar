"""Overseas API discovery, never a substitute for official eligibility evidence.

One bounded GET per source per daily run; no credential in URL, logs, report or
public data. Only established organizer URL patterns are handed to the existing
robots-aware verifier. No raw feed or unverified listing is published.
"""
import datetime as dt
import json
import os
import sys
from pathlib import Path
from urllib import request, error
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

SPECS={
    'CLIST': ('https://clist.by/api/v4/contest/?limit=100&upcoming=true&format=json','https://clist.by/api/v4/doc/','objects'),
    'GTM Hackathons': ('https://gtmhackathons.com/api/events','https://gtmhackathons.com/docs','events'),
    'Hackalendar': ('https://hackalendar.com/api/events','https://hackalendar.com/api','data'),
    'Brabble': ('https://brabble.ai/api/listings?hub=hackathons&mode=ONLINE&limit=50','https://brabble.ai/developers','listings'),
    'Codeforces': ('https://codeforces.com/api/contest.list?gym=false','https://codeforces.com/apiHelp/methods','result'),
}
LIMIT=2_000_000
MAX_HINTS=30
KST=ZoneInfo('Asia/Seoul')

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def headers(name,env):
    h={'Accept':'application/json','User-Agent':'AI-Career-Radar/1.0'}
    if name=='CLIST':
        user,key=(env.get(k,'').strip() for k in ('CLIST_USERNAME','CLIST_API_KEY'))
        if not user or not key or any(c in user+key for c in '\r\n'):return None
        h['Authorization']='ApiKey '+user+':'+key
    if name=='Brabble' and env.get('BRABBLE_API_KEY','').strip():
        h['Authorization']='Bearer '+env['BRABBLE_API_KEY'].strip()
    return h

def fetch(url,h,opener=None):
    opener=opener or request.build_opener(NoRedirect())
    with opener.open(request.Request(url,headers=h),timeout=15) as res:
        if res.status!=200 or res.geturl()!=url:raise ValueError('unexpected status or redirect')
        raw=res.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError('response limit')
    return json.loads(raw)

def rows_of(name,obj):
    if name=='GTM Hackathons' and isinstance(obj,list):rows=obj
    elif isinstance(obj,dict):
        if name=='Codeforces' and obj.get('status')!='OK':raise ValueError('provider status')
        rows=obj.get(SPECS[name][2])
        if name=='GTM Hackathons' and rows is None:
            # The public list may use a data/items envelope; reject all other shapes.
            rows=obj.get('data',obj.get('items'))
    else:rows=None
    if not isinstance(rows,list) or any(not isinstance(x,dict) for x in rows):raise ValueError('list schema')
    return rows

def safe_hint(name,row):
    from .global_parser import AI
    from .global_sources import GLOBAL
    from .global_collector import event_url
    from .official_collect import sensitive
    title=next((row[k] for k in ('event','title','name') if isinstance(row.get(k),str) and row[k].strip()),'')
    title=' '.join(title.split())
    if not 5<=len(title)<=180 or not AI.search(title) or sensitive(title):return None
    if row.get('cancelled') is True:return None
    # Registration links take precedence; reject tracking/credential URLs instead
    # of passing arbitrary external addresses into the crawler.
    for key in ('registrationUrl','registration_url','official_url','source_url','href','url'):
        url=row.get(key)
        if not isinstance(url,str) or not 8<=len(url)<=1000 or sensitive(url):continue
        try:
            p=urlsplit(url)
            if p.scheme!='https' or p.username or p.password or p.port not in (None,443) or p.query or p.fragment:continue
        except ValueError:continue
        for spec in GLOBAL:
            normalized=event_url(spec,spec.url,url)
            if normalized:
                return {'provider':name,'source':spec.name,'url':normalized,'title':title}
    return None

def probe(name,env,fetcher=fetch,allow_unkeyed_brabble=False):
    status={'name':name,'state':'pending','rows':0,'hints':0,'http_status':None}
    h=headers(name,env)
    if name=='Codeforces' and not allow_unkeyed_brabble:
        status['state']='reference_only'
        return status,[]
    if h is None or (name=='Brabble' and 'Authorization' not in h and not allow_unkeyed_brabble):return status,[]
    try:
        obj=fetcher(SPECS[name][0],h)
        status['http_status']=200
        rows=rows_of(name,obj)
        status['rows']=len(rows)
        from .identity import canonical_url
        hints={}
        for row in rows[:1000]:
            x=safe_hint(name,row)
            if x:hints.setdefault(canonical_url(x['url']),x)
            if len(hints)>=MAX_HINTS:break
        status.update(state='ok' if rows else 'empty',hints=len(hints))
        return status,list(hints.values())
    except error.HTTPError as exc:
        status.update(state='auth_required' if exc.code in (401,403) else 'rate_limited' if exc.code==429 else 'http_error',http_status=exc.code)
    except (TimeoutError,error.URLError):status['state']='network_error'
    except (ValueError,TypeError,UnicodeError):status['state']='schema_error'
    except Exception:status['state']='error'
    return status,[]

def validate_report(obj):
    if not isinstance(obj,dict) or not isinstance(obj.get('results'),list) or not isinstance(obj.get('hints'),list):raise ValueError('invalid report')
    at=dt.datetime.fromisoformat(obj['checked_at'])
    if at.tzinfo is None:raise ValueError('invalid checked_at')
    results=obj['results']
    if len(results)!=len(SPECS) or {x['name'] for x in results}!=set(SPECS):raise ValueError('invalid sources')
    for x in results:
        if x['state'] not in ('pending','reference_only','ok','empty','auth_required','rate_limited','http_error','network_error','schema_error','error'):raise ValueError('invalid state')
        if any(type(x[k]) is not int or x[k]<0 for k in ('rows','hints')) or x['hints']>MAX_HINTS or x['hints']>x['rows']:raise ValueError('invalid counts')
        if x['http_status'] is not None and (type(x['http_status']) is not int or not 100<=x['http_status']<=599):raise ValueError('invalid HTTP status')
    if len(obj['hints'])>len(SPECS)*MAX_HINTS:raise ValueError('hint limit')
    for x in obj['hints']:
        if x.get('provider') not in SPECS or safe_hint(x['provider'],{'title':x.get('title'),'url':x.get('url')})!=x:raise ValueError('invalid hint')
    return obj

def collect_report(env=None,old=None,now=None,force=False,fetcher=fetch):
    env=os.environ if env is None else env
    now=now or dt.datetime.now(KST)
    # Reuse only sanitized counts on repeated production runs within 12 hours.
    if old and not force:
        try:
            saved=validate_report({**old,'hints':[]})
            age=now-dt.datetime.fromisoformat(saved['checked_at'])
            if dt.timedelta(0)<=age<dt.timedelta(hours=12):
                return {**saved,'cached':True}
        except (ValueError,KeyError,TypeError):pass
    results=[];hints=[]
    for name in SPECS:
        result,found=probe(name,env,fetcher,allow_unkeyed_brabble=force)
        results.append(result);hints.extend(found)
    return validate_report({'checked_at':now.isoformat(timespec='seconds'),'results':results,'hints':hints,'cached':False})

def verify_discoveries(report,today,known_urls=(),client_factory=None):
    from .network import Client
    from .global_sources import GLOBAL
    from .global_collector import get_rules
    from .global_parser import inspect_global,AI,clean
    from .apart_parser import inspect_apart
    from .source_types import html_page
    from .details import enrich_notice
    from .identity import canonical_url,normalize_title
    report=validate_report(report)
    client_factory=client_factory or Client
    seen={canonical_url(u) for u in known_urls}
    rows=[];checked=0
    for x in report['hints']:
        k=canonical_url(x['url'])
        if k in seen:continue
        seen.add(k)
        if checked>=4:break
        checked+=1
        try:
            spec=next(s for s in GLOBAL if s.name==x['source'])
            client=client_factory(x['url'],budget=12,attempts=1)
            raw,enc,_=client.get(x['url'])
            page=html_page(raw,enc)
            # API title is only a hint. Require the organizer page's matching heading.
            heads=[clean(h)[:180] for h in page.head if normalize_title(clean(h))==normalize_title(x['title'])]
            if not heads or not AI.search(' '.join(page.lines())):continue
            rules,rules_url=get_rules(spec,x['url'],page,client)
            title=heads[0]
            source=spec.name+' · 발견: '+x['provider']
            row,_=inspect_apart(page,title,source,x['url'],today) if spec.global_kind=='apart' else inspect_global(page,rules,title,source,x['url'],today)
            if row:
                row['rules_url']=rules_url
                rows.append(enrich_notice(row,page,x['url']))
        except Exception:continue
    return rows,checked

def public_report(report,checked=0,accepted=0):
    report=validate_report(report)
    return {'checked_at':report['checked_at'],'cached':bool(report.get('cached')),
            'results':[{k:x[k] for k in ('name','state','rows','hints','http_status')} for x in report['results']],
            'detail_checked':checked,'verified_count':accepted}

def source_status(report,verified=()):
    return [dict(name=x['name']+' (API 발견용)',ok=x['state'] in ('ok','empty'),count=sum(row.get('source','').endswith(' · 발견: '+x['name']) for row in verified),confirmed=sum(row.get('source','').endswith(' · 발견: '+x['name']) for row in verified),
                 status='ok' if x['state'] in ('ok','empty') else x['state'] if x['state'] in ('pending','reference_only') else 'failed',
                 group='글로벌·API 발견용',error=f"원시 응답 {x['rows']}건 · AI 원문 후보 {x['hints']}건 · {x['state']} · 별도 공식 원문 검증 필수"+
                 (' · 이전 12시간 집계 재사용' if report.get('cached') else '')) for x in report['results']]

def main():
    force='--live' in sys.argv
    old=None
    if not force:
        p=Path('site/data.json')
        if p.exists():old=json.loads(p.read_text(encoding='utf-8')).get('global_api_discovery')
    report=collect_report(old=old,force=force)
    # The internal handoff never becomes an uploaded artifact or public catalog.
    path=Path(os.environ.get('RADAR_GLOBAL_API_REPORT','/tmp/radar-global-api.json'))
    path.write_text(json.dumps(report,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(public_report(report),ensure_ascii=False),flush=True)
    if force and not any(x['name']=='CLIST' and x['state'] in ('ok','empty') for x in report['results']):raise SystemExit(1)
if __name__=='__main__':main()
