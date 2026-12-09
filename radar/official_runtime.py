"""Bounded, credential-free public API candidate handoff.
API response counts are not verified opportunities. Only exact source titles and
allowlisted original links are retained. Direct notice checks use existing policy-aware
transport and eligibility parser. No raw body, contact fields or credentials are published.
"""
import re, datetime as dt
from .youth_match import conditions,valid_conditions
from urllib.parse import urlsplit, parse_qsl, urljoin, unquote
from .domestic_parser import AI_WORD, EXCLUDED, inspect_domestic
from .identity import canonical_url
from .official_collect import sensitive
from .network import Client
from .source_types import html_page
from .details import enrich_notice
MAPPINGS={
 '04':('plcyNm','plcyNo','https://www.youthcenter.go.kr/',{'www.youthcenter.go.kr'}),
 '02':('biz_pbanc_nm','detl_pg_url','https://www.k-startup.go.kr/',{'k-startup.go.kr','www.k-startup.go.kr'}),
 '08':('bizNm','hopgUrlAddr','https://www.busan.go.kr/',{'busan.go.kr','www.busan.go.kr','young.busan.go.kr','busanyouth.net','www.busanyouth.net'}),
 '09':('pblancNm','pblancUrl','https://www.bizinfo.go.kr/',{'www.bizinfo.go.kr','bizinfo.go.kr'}),
 '10':('subject','viewUrl','https://www.msit.go.kr/',{'www.msit.go.kr','msit.go.kr'}),
 '11':('title','viewUrl','https://www.mss.go.kr/',{'www.mss.go.kr','mss.go.kr'}),
 '16':('title','link','https://www.bizinfo.go.kr/',{'www.bizinfo.go.kr','bizinfo.go.kr'}),
 '17':('nttNm','bizinfoUrl','https://www.bizinfo.go.kr/',{'www.bizinfo.go.kr','bizinfo.go.kr'}),
 '18':('pbancNm','aplyUrlAddr','https://www.socialenterprise.or.kr/',{'www.socialenterprise.or.kr','socialenterprise.or.kr','www.seis.or.kr','seis.or.kr'}),
}
# Only directly evidenced official public notices are eligible for automated checks;
# license-limited and unreviewed sources remain link-only.
DIRECT={'01','02','08','10','11'}
# Official published exam-plan notice, not an API success or an extracted exam schedule.
REFERENCE_LINKS=[{'source':'Q-Net','title':'2027년도 국가기술자격검정 시행계획 공고','url':'https://www.q-net.or.kr/man004.do?ARTL_SEQ=5283125&BOARD_ID=Q001&gSite=Q&id=man00402&notiType=10','reason':'공식 시행계획 원문 · 종목별 접수일 및 응시자격은 원문 확인'}]
def safe_notice(url,source):
    if source=='04':
        return url if not sensitive(unquote(url)) and re.fullmatch(r'https://www\.youthcenter\.go\.kr/youthPolicy/ythPlcyTotalSearch/ythPlcyDetail/[0-9]{10,40}',url) else ''
    if source=='01':
        try:
            p=urlsplit(url)
            return url if not sensitive(unquote(url)) and p.scheme=='https' and p.hostname=='www.kaggle.com' and not p.query and not p.fragment and not p.username and not p.password and p.port in (None,443) and re.fullmatch(r'/competitions/[a-zA-Z0-9_-]+',p.path) else ''
        except ValueError:return ''
    if source not in MAPPINGS or not url:return ''
    try:
        _,_,base,hosts=MAPPINGS[source]
        url=urljoin(base,url);p=urlsplit(url)
        if p.scheme!='https' or p.hostname not in hosts or p.username or p.password or p.port not in (None,443) or p.fragment or sensitive(unquote(url)):return ''
        if not p.path.strip('/') or p.path.rstrip('/').lower().endswith(('/main','/index','/list','/list.do','/login','/login.do')):return ''
        if any(re.search(r'key|token|auth|secret|password|redirect|returnurl',k,re.I) or '://' in v for k,v in parse_qsl(p.query)):return ''
        if not p.query and not re.search(r'/\d{3,}(?:/|$)',p.path):return ''
        return url
    except ValueError:return ''
def candidates(spec,rows):
    sid=spec['id'];out=[];seen=set()
    for row in rows:
        if sid=='01':
            slug=row.get('ref','');title=row.get('title','')
            if not isinstance(slug,str) or not re.fullmatch(r'[a-zA-Z0-9_-]+',slug):continue
            url='https://www.kaggle.com/competitions/'+slug
        elif sid=='04':
            title=row.get('plcyNm','');policy_id=row.get('plcyNo','')
            if not isinstance(policy_id,str) or not re.fullmatch(r'[0-9]{10,40}',policy_id):continue
            if sensitive(policy_id):continue
            url='https://www.youthcenter.go.kr/youthPolicy/ythPlcyTotalSearch/ythPlcyDetail/'+policy_id
        elif sid in MAPPINGS:
            tk,uk,_,_=MAPPINGS[sid];title=row.get(tk,'');url=row.get(uk,'')
        else:continue
        if not isinstance(title,str) or not isinstance(url,str) or not title.strip() or len(title)>220 or sensitive(title):continue
        if EXCLUDED.search(title):continue
        if sid=='04':
            if not (AI_WORD.search(title) or re.search(r'자격증|취업|창업|교육|직무|역량|디지털|공모전|IT|재직|응시료|훈련|일학습',title,re.I)):continue
        elif sid!='01' and not AI_WORD.search(title):continue
        url=safe_notice(url,sid)
        if not url:continue
        key=canonical_url(url)
        if key in seen:continue
        seen.add(key)
        out.append({'id':sid,'title':title.strip(),'url':url,'source':spec['name'],'status':'review','reason':'참가 자격·접수기간·공식 원문 확인 필요'})
        if sid=='04':
            out[-1]['conditions']=conditions(row)
            out[-1]['reason']='공식 API 조건 기반 사전진단 · 최종 자격은 원문 확인'
        if len(out)>=(60 if sid=='04' else 10):break
    return out
def validate_report(report):
    if not isinstance(report,dict) or not isinstance(report.get('results'),list) or not isinstance(report.get('candidates'),list):raise ValueError('invalid API report')
    from .official_api import manifest
    ids={x['id'] for x in manifest()['services']}
    actual={x['id'] for x in report['results']}
    if actual not in (ids,ids-{'04'}) or len(report['results'])!=len(actual):raise ValueError('API source mismatch')
    dt.datetime.fromisoformat(report['checked_at'])
    for x in report['results']:
        if not all(type(x.get(k)) is int and x[k]>=0 for k in ('rows','review','accepted')):raise ValueError('invalid API counts')
    if len(report['candidates'])>250:raise ValueError('candidate limit exceeded')
    for x in report['candidates']:
        if x.get('status')!='review' or not safe_notice(x['url'],x['id']) or not isinstance(x.get('title'),str) or len(x['title'])>220:raise ValueError('invalid review candidate')
        if 'conditions' in x and (x['id']!='04' or not valid_conditions(x['conditions'])):raise ValueError('invalid youth conditions')
    return report
def verify_candidates(report,today,client_factory=Client):
    found=[];observations={};checked=0
    for x in report['candidates']:
        if x['id'] not in DIRECT or checked>=6:continue
        checked+=1
        try:
            raw,enc,_=client_factory(x['url'],budget=15,attempts=1).get(x['url'])
            page=html_page(raw,enc)
            if x['id']=='01':
                from .global_sources import GLOBAL
                from .global_collector import get_rules
                from .global_parser import inspect_global
                spec=next(s for s in GLOBAL if s.name=='Kaggle')
                rules,rules_url=get_rules(spec,x['url'],page,client_factory(x['url'],budget=15,attempts=1))
                row,reason=inspect_global(page,rules,x['title'],'Kaggle',x['url'],today)
                if row:row['rules_url']=rules_url
                obs={'state':'confirmed'} if row else {'state':'unparsed','reason':reason}
            else:
                row,obs=inspect_domestic(page,x['title'],x['source']+' 공식 API',x['url'],today)
            # Do not override a successful existing source observation with a failed API candidate.
            if row:
                observations[canonical_url(x['url'])]=obs
                found.append(enrich_notice(row,page,x['url']))
        except Exception:continue
    return found,observations,checked
def public_report(report,old=None,verified=(),checked=0):
    validate_report(report)
    # Reuse pending discoveries on an outage; never call old rows fresh or eligible.
    prior={canonical_url(x['url']):dict(x,reason='이전 API 후보 · 원문 재확인 필요') for x in (old or {}).get('candidates',[]) if x.get('id') and safe_notice(x.get('url',''),x['id'])}
    successful={x['id'] for x in report['results'] if x['state'] in ('ok','empty')}
    prior={k:x for k,x in prior.items() if x['id'] not in successful}
    prior.update({canonical_url(x['url']):x for x in report['candidates']})
    for x in verified:prior.pop(canonical_url(x['url']),None)
    return {'reference_links':REFERENCE_LINKS,'checked_at':report['checked_at'],'results':[{k:x[k] for k in ('id','name','role','state','rows','review')} for x in report['results']],
            'pending':report['pending'],'candidates':list(prior.values())[:250],'verified_count':len(verified),'detail_checked':checked}
