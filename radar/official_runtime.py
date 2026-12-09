"""Bounded, credential-free public API candidate handoff.
API response counts are not verified opportunities. Only exact source titles and
allowlisted original links are retained. Direct notice checks use existing policy-aware
transport and eligibility parser. No raw body, contact fields or credentials are published.
"""
import re, datetime as dt
from .youth_match import conditions,valid_conditions
from urllib.parse import urlsplit, parse_qsl, urljoin, unquote
from .domestic_parser import AI_WORD, EXCLUDED, inspect_domestic, candidate, matched_scope, labelled_period, eligibility_text, CLOSED, PERIOD, labelled_eligibility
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
        elif sid!='01' and not AI_WORD.search(title) and not (sid in DIRECT and candidate(title,True)):continue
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
def verification_queue(rows,limit=12):
    # Round robin by source; reserve no more than four checks per source.
    buckets={};seen=set()
    for x in rows:
        sid=x.get('id');url=x.get('url','')
        if not safe_notice(url,sid):continue
        if sid=='04':
            # Review only; prioritize policies with an explicit structured window.
            if x.get('conditions',{}).get('period') not in ('dated','rolling'):continue
        elif sid not in DIRECT:continue
        key=canonical_url(url)
        if key in seen:continue
        seen.add(key);buckets.setdefault(sid,[]).append(x)
    for i in range(4):
        for group in buckets.values():
            if i<len(group) and limit>0:
                yield group[i];limit-=1

def unique_period(scope):
    periods=set()
    for i,line in enumerate(scope):
        if PERIOD.match(line):
            p=labelled_period(scope[i:i+4])
            if p:periods.add(p[:2])
    return len(periods)<=1

def verify_candidates(report,today,client_factory=Client,audit=None):
    found=[];observations={};checked=0
    audit=audit if audit is not None else {}
    for x in verification_queue(report['candidates']):
        checked+=1;key=canonical_url(x['url']);audit[key]='unconfirmed'
        try:
            raw,enc,final=client_factory(x['url'],budget=15,attempts=1).get(x['url'])
            if not safe_notice(final,x['id']) or canonical_url(final)!=key:
                audit[key]='redirect_review';continue
            page=html_page(raw,enc)
            if x['id']=='04':
                scope=matched_scope(page,x['title'])
                if not scope:audit[key]='title_missing';continue
                if CLOSED.search(' '.join(scope[:8])):audit[key]='closed';continue
                period=labelled_period(scope)
                if period and period[1]<today:audit[key]='closed';continue
                if period and not unique_period(scope):audit[key]='date_conflict';continue
                audit[key]='policy_conditions_found' if period and eligibility_text(scope) else 'policy_title_found'
                # Youth policy remains review-only even if the original is accessible.
                continue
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
                scope=matched_scope(page,x['title'])
                if not scope:audit[key]='title_missing';continue
                if not unique_period(scope):audit[key]='date_conflict';continue
                row,obs=inspect_domestic(page,x['title'],x['source']+' 공식 API',x['url'],today)
            # Do not override a successful existing source observation with a failed API candidate.
            if row:
                if row['deadline']<today:audit[key]='closed';continue
                observations[key]=obs
                found.append(enrich_notice(row,page,x['url']));audit[key]='verified'
            elif obs.get('state')=='restricted':audit[key]='restricted'
            elif obs.get('state')=='closed_explicit':audit[key]='closed'
            else:audit[key]='evidence_missing'
        except Exception:audit[key]='access_unconfirmed';continue
    return found,observations,checked
def public_report(report,old=None,verified=(),checked=0,audit=None):
    validate_report(report)
    # Reuse pending discoveries on an outage; never call old rows fresh or eligible.
    prior={canonical_url(x['url']):dict({k:v for k,v in x.items() if k!='detail_status'},reason='이전 API 후보 · 원문 재확인 필요') for x in (old or {}).get('candidates',[]) if x.get('id') and safe_notice(x.get('url',''),x['id'])}
    successful={x['id'] for x in report['results'] if x['state'] in ('ok','empty')}
    prior={k:x for k,x in prior.items() if x['id'] not in successful}
    prior.update({canonical_url(x['url']):x for x in report['candidates']})
    for x in verified:prior.pop(canonical_url(x['url']),None)
    # Never carry forward a stale positive detail result.
    labels={'redirect_review':'원문 주소 변경 · 재확인 필요','title_missing':'원문 제목 일치 미확인','closed':'원문 접수 종료 확인','date_conflict':'복수 접수기간 · 원문 확인 필요','policy_conditions_found':'정책 원문 신청기간·대상 문구 확인 · 개인 자격 별도 확인','policy_title_found':'정책 원문 제목 확인 · 신청조건 미확인','restricted':'원문 참가 제한 확인','evidence_missing':'원문 접수기간·참가자격·AI 근거 부족','access_unconfirmed':'원문 접근 미확인','unconfirmed':'원문 검증 미완료'}
    for k,state in (audit or {}).items():
        if k in prior and state in labels:prior[k]=dict(prior[k],reason=labels[state],detail_status=state)
    from collections import Counter
    return {'reference_links':REFERENCE_LINKS,'checked_at':report['checked_at'],'results':[{k:x[k] for k in ('id','name','role','state','rows','review')} for x in report['results']],
            'pending':report['pending'],'candidates':list(prior.values())[:250],'verified_count':len(verified),'detail_checked':checked,'verification_outcomes':dict(Counter((audit or {}).values()))}
