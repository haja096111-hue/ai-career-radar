"""Conservative API opportunity mapper. No public raw payload or credential.
Only unambiguous structured recruitment dates, direct HTTPS notice URLs, AI relevance
and explicit general-individual eligibility can enter the shared reconciliation pipeline.
License-limited sources and generic references remain discovery/review only.
"""
import datetime as dt, hashlib, json, os, re
from urllib.parse import urlsplit,parse_qsl
from .config import AI, BAD_TITLE
from .eligibility import restriction_reason
from .domestic_parser import labelled_eligibility, PROHIBIT, CLOSED
from .identity import canonical_url
from .schema import validate_dataset
from .archive import reconcile

# API fields confirmed in run 48230990431. Application dates, not event/posted dates.
FIELDS={
 '02':('biz_pbanc_nm','detl_pg_url','pbanc_rcpt_bgng_dt','pbanc_rcpt_end_dt','aply_trgt_ctnt','supt_regin'),
 '08':('bizNm','hopgUrlAddr','aplyBgngYmd','aplyEndYmd','trgtNm',''),
 '18':('pbancNm','aplyUrlAddr','pbancBgngYmd','pbancEndYmd','pbancTrgtCdNm','sprtRgnNm'),
}
# Restricted publication: 09/17 KOGL-3, 16 terms unconfirmed. 18 application URL may
# be a generic portal and target code insufficient, so hold for direct notice review.
PUBLISH={'02','08'}
HOSTS={'02':{'k-startup.go.kr','www.k-startup.go.kr'},
       '08':{'busan.go.kr','www.busan.go.kr','young.busan.go.kr','busanyouth.net','www.busanyouth.net'}}
HARD_LIMIT=re.compile(r'사업자등록|사업자\s*등록|법인|중소기업|창업기업|기업\s*대표|예비창업자|재학생|청년|소속|재직|거주|연령|만\s*\d+\s*세|팀\s*필수|제외|제한\s*대상')
def sensitive(s):
    return any(os.environ.get(k) and os.environ[k] in s for k in ('DATA_GO_KR_SERVICE_KEY','BIZINFO_API_KEY','KAGGLE_API_TOKEN','YOUTH_POLICY_API_KEY'))
def textval(row,key):
    v=row.get(key,'')
    if not isinstance(v,str):return ''
    if sensitive(v):return ''
    return v.strip()
def day(s):
    # Only exact date strings; no guessing dates or discarding an explicit time.
    if re.fullmatch(r'20\d{6}',s):s=s[:4]+'-'+s[4:6]+'-'+s[6:8]
    elif re.fullmatch(r'20\d{2}[.-]\d{2}[.-]\d{2}',s):s=s.replace('.','-')
    else:return ''
    try:return dt.date.fromisoformat(s).isoformat()
    except ValueError:return ''
def direct_url(s,source):
    try:
        p=urlsplit(s)
        if p.scheme!='https' or p.hostname not in HOSTS.get(source,set()) or p.username or p.password or p.port not in (None,443) or p.fragment or sensitive(s):return ''
        if not p.path.strip('/') or p.path.rstrip('/').lower().endswith(('/main','/index','/list','/list.do','/login','/login.do')):return ''
        # Never expose query secrets or external redirect URLs.
        if any(re.search(r'key|token|auth|secret|password|redirect|returnurl',k,re.I) for k,v in parse_qsl(p.query)):return ''
        if not p.query and not re.search(r'/\d{3,}(?:/|$)',p.path):return ''
        return s
    except ValueError:return ''
def explicit_general(s):
    if not s or HARD_LIMIT.search(s) or restriction_reason(s):return ''
    # A plain category "일반인" alone is not proof of eligibility.
    if not re.search(r'국민\s*누구나|전\s*국민|대한민국\s*국민|누구나|자격\s*제한\s*없음|일반인\s*(?:누구나|참가\s*가능|신청\s*가능)',s):return ''
    return labelled_eligibility(['신청대상: '+s]) or ''
def benign(s):
    return not s or s in ('-','해당없음','해당 없음','제한없음','제한 없음','무관','없음','전체')
def map_row(spec,row,today):
    id=spec['id']
    if id not in PUBLISH:return None
    fields=FIELDS[id]
    title,url,start,end,elig,region=[textval(row,k) for k in fields]
    if not title or len(title)>220 or not AI.search(title) or BAD_TITLE.search(title) or CLOSED.search(title) or PROHIBIT.search(title):return None
    if id=='02':
        if textval(row,'rcrt_prgs_yn')!='Y':return None
        if not all(benign(textval(row,k)) for k in ('aply_excl_trgt_ctnt','biz_enyy','biz_trgt_age')):return None
        if HARD_LIMIT.search(textval(row,'aply_trgt')):return None
    if id=='08' and textval(row,'paReStat') not in ('모집중','접수중','신청가능'):return None
    start,end=day(start),day(end)
    if not start or not end or start>end or end<today or (dt.date.fromisoformat(end)-dt.date.fromisoformat(start)).days>370:return None
    eligibility=explicit_general(elig)
    if not eligibility or len(eligibility)>400:return None
    if id=='02' and region not in ('전국','전국·지역 제한 미기재',''):return None
    url=direct_url(url,id)
    if not url:return None
    # Keep the exact source title and public link; never publish provider contact fields.
    return dict(id=hashlib.sha256((canonical_url(url)+'|'+start+'|'+title).encode()).hexdigest()[:24],
        title=title,source=spec['name']+' 공식 API',url=url,start=start,deadline=end,
        eligibility=eligibility,region='부울경 언급' if id=='08' else '전국·지역 제한 미기재',
        category='지원사업',description='',prize='',verified=True,ai_evidence=title,
        application_evidence=start+' ~ '+end)
def map_rows(spec,rows,today):
    found=[];review=0
    for row in rows:
        mapped=map_row(spec,row,today)
        if mapped:found.append(mapped)
        elif spec['role'] in ('opportunity','discovery'):review+=1
    return found,review
def ids(items):return {a for x in items for a in [x['id'],*x.get('alias_ids',[])]}
def dryrun(found,path=None):
    from pathlib import Path
    path=Path(path) if path else Path(__file__).resolve().parents[1]/'site/data.json'
    before=path.read_bytes();old=json.loads(before)
    validate_dataset(old)
    t=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
    items,added,_=reconcile(old['items'],[],found,{},t,t[:10])
    expected=ids(old['items'])
    assert expected<=ids(items),'historical ID loss'
    assert path.read_bytes()==before,'live snapshot modified'
    validate_dataset(dict(old,items=items,added=added))
    return {'before':len(old['items']),'after':len(items),'historical_ids':len(expected),'missing_ids':len(expected-ids(items)),'new':added,'mapped':len(found)}
