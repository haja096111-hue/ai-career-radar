"""Edition-specific official YBM notice verification; no inferred current year."""
import datetime as dt
import re
from urllib.parse import urlsplit,parse_qs
from .parser import ident
from .identity import dedup_key
from .eligibility import restriction_reason
from .details import enrich_notice
URL='https://www.ybmbooksam.com/html/event/booster_ai_2027/index.html?eventSeq=10116'
TITLE='YBM 부스터 AI영상 공모전'
SOURCE='YBM 공식 공모전'
def official_url(url):
    try:
        p=urlsplit(url)
        return p.scheme=='https' and p.hostname=='www.ybmbooksam.com' and p.port in (None,443) and not p.username and not p.password and not p.fragment and p.path=='/html/event/booster_ai_2027/index.html' and parse_qs(p.query)=={'eventSeq':['10116']}
    except ValueError:return False
def inspect(page,title,source,url,today):
    fail=lambda reason:(None,{'state':'unparsed','reason':reason})
    if not official_url(url):return fail('not the configured YBM edition')
    body=' '.join(page.lines())
    # Narrow to the competition overview rather than the registration form.
    blocks=list(re.finditer(r'공모\s*개요\s*(.{10,1800}?)심사\s*기준',body))
    scopes=[m.group(1) for m in blocks if '참가 자격' in m.group(1) or re.search(r'참가\s*자격',m.group(1))]
    if len(scopes)!=1:return fail('overview not uniquely located')
    scope=scopes[0]
    elig=re.search(r'참가\s*자격\s*(.*?)\s*참가\s*형태',scope)
    team=re.search(r'참가\s*형태\s*(.*?)\s*공모\s*접수',scope)
    period=re.search(r'공모\s*접수\s*(\d{1,2})월\s*(\d{1,2})일\s*\(([월화수목금토일])\)\s*[~～–]\s*(\d{1,2})월\s*(\d{1,2})일\s*\(([월화수목금토일])\)\s*(?=1차\s*심사)',scope)
    award=re.search(r'수상작\s*발표일\s*\(\s*(20\d{2})[.년]\s*1[.월]\s*14(?:일)?\s*\)',body)
    ai=re.search(r'상업적\s*이용이\s*가능한\s*생성형\s*AI\s*서비스\s*사용\s*필수',body)
    if not all((elig,team,period,award,ai)):return fail('required official evidence missing')
    eligibility=elig.group(1).strip();participation=team.group(1).strip()
    if not re.search(r'만\s*14세\s*이상\s*누구나',eligibility) or restriction_reason(eligibility) or not re.search(r'1인\s*1작품',participation):return fail('individual eligibility changed')
    if re.search(r'접수\s*(?:종료되었습니다|마감\s*완료)|공모전\s*취소',scope):return None,{'state':'closed_explicit','reason':'explicit closure in official overview'}
    try:
        y=int(award[1])-1
        sm,sd,sw,em,ed,ew=period.groups()
        start=dt.date(y,int(sm),int(sd));end=dt.date(y,int(em),int(ed))
        birth=re.search(r'(20\d{2})년\s*(\d{1,2})월\s*(\d{1,2})일\s*이전\s*출생자',eligibility)
        if not birth or tuple(map(int,birth.groups()))!=(y-14,start.month,start.day):return fail('birth cutoff and edition inconsistent')
        if start>end or (end-start).days>90 or '월화수목금토일'[start.weekday()]!=sw or '월화수목금토일'[end.weekday()]!=ew:return fail('weekday/date mismatch')
    except ValueError:return fail('invalid official date')
    # This is a specific edition; unexpected date changes require re-review.
    if y!=2026 or (start.isoformat(),end.isoformat())!=('2026-11-26','2026-12-20'):return fail('edition dates changed; review required')
    evidence=period.group(0).strip()
    details={k:{'text':v,'url':url,'label':label} for k,v,label in [('eligibility',eligibility,'참가 자격'),('team',participation,'참가 형태'),('application',evidence,'공모 접수'),('ai_policy',ai.group(0),'AI 활용')]}
    prize=re.search(r'총\s*상금\s*(\d[\d,]*\s*만\s*원)',body)
    if prize:details['prizes']={'text':prize.group(1),'url':url,'label':'총 상금'}
    row=dict(id=ident(TITLE),title=TITLE,source=SOURCE,url=url,start=start.isoformat(),deadline=end.isoformat(),eligibility=eligibility+' / '+participation,region='전국·지역 제한 미기재',category='AI 영상·숏폼',description='',prize=prize.group(0) if prize else '',verified=True,ai_evidence=ai.group(0),application_evidence=evidence+' / '+award.group(0),evidence_origin={'url':url,'method':'matched_notice'})
    return enrich_notice(row,page,url,details),{'state':'confirmed'}
def can_promote(base,row):
    # Exact official edition and already matched notice; no generalized domain trust.
    return official_url(row['url']) and row.get('source')==SOURCE and row.get('evidence_origin',{}).get('url')==row['url'] and row.get('verified') is True and dedup_key(base)==dedup_key(row)=='ybm-booster-video-2026'
