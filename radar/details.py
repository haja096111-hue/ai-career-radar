"""Conservative labelled notice evidence. Unknown fields are never inferred."""
import re, datetime as dt
from urllib.parse import urljoin, urlsplit
from decimal import Decimal, InvalidOperation
from .identity import normalize_title

# Match complete labels, not incidental mentions of a prize or organiser.
LABELS={
 'organizer':r'주최(?:기관|사)?|주최\s*[·/]\s*주관|organizer|organiser|sponsor(?: and administrator)?',
 'operator':r'주관(?:기관|사)?|운영기관|administrator|co-organizer',
 'submission':r'필수\s*제출물|제출\s*(?:물|서류|형식)|출품\s*규격|submission requirements|required submissions?|what (?:do|to) (?:i )?submit',
 'judging':r'심사\s*(?:기준|항목|방법)|평가\s*(?:기준|항목)|judging criteria|evaluation criteria|scoring criteria',
 'prizes':r'시상\s*(?:내역|규모|계획)|상금|총상금|경품|prizes?|prize pool|awards?',
 'fee':r'참가비|응모료|접수비|신청비|entry fee|registration fee|participation fee|cost to enter',
 'team':r'참가\s*(?:인원|형태)|팀\s*구성|팀원\s*수|team size|team requirements|solo or team',
 'mode':r'참가\s*방식|진행\s*방식|개최\s*장소|event format|participation format|location',
 'results':r'결과\s*발표(?:일)?|수상자\s*발표(?:일)?|당선작\s*발표(?:일)?|winners announced|results announcement',
 'ai_policy':r'AI\s*(?:활용|사용)\s*(?:규정|기준|조건|제한)|생성형\s*AI\s*(?:활용|사용)\s*(?:규정|기준|조건)|AI (?:usage|use) (?:policy|rules)|AI tools and your report',
 'rights':r'저작권(?:\s*및\s*지식재산권)?|지식재산권|권리\s*귀속|intellectual property(?: rights)?|ownership|copyright',
 'publication':r'결과물\s*공개|작품\s*공개|포트폴리오\s*공개|publication(?: policy)?|public disclosure|infohazard review',
 'duplicates':r'중복\s*(?:출품|응모|제출)|duplicate submissions?|multiple entries',
 'certificate':r'참가\s*확인서|수료증|인증서|상장|certificate(?: of participation)?',
 'eligibility':r'참가\s*(?:자격|대상)|응모\s*(?:자격|대상)|신청\s*(?:자격|대상)|eligibility|who can participate',
 'application':r'접수\s*(?:기간|일정)|응모\s*기간|신청\s*기간|모집\s*기간|공모\s*기간|출품\s*기간|submission period|application period|registration period|registration and submission period'
}
RX=[(key,re.compile(r'^\s*(?:[○●■□◆▶※·\-]|\d+[.)])?\s*[\[(]?\s*(?:'+pattern+r')\s*[\])]?\s*(?::|：|\s+-\s+)\s*(.*)$|^\s*[\[(]?\s*(?:'+pattern+r')\s*[\])]?\s*$',re.I)) for key,pattern in LABELS.items()]
BOUNDARY=re.compile(r'^(?:관련|추천|인기|다른|최근 본)\s*(?:공모전|대회|활동)|^(?:related competitions|other hackathons|recommended events|footer|privacy policy)$',re.I)
GENERIC=re.compile(r'^(?:더보기|자세히 보기|원문 보기|문의하기|로그인|learn more|read more|view details|sign in|apply now|join hackathon)$',re.I)

def label(line):
    for key,rx in RX:
        m=rx.fullmatch(line)
        if m:return key,(m.group(1) or '').strip()
    return None

def scope_for_title(lines,title):
    n=normalize_title(title)
    hits=[i for i,l in enumerate(lines) if n and normalize_title(l)==n]
    if not hits:return []
    scopes=[]
    for i in hits:
        selected=[]
        for l in lines[i+1:i+161]:
            if BOUNDARY.search(l):break
            selected.append(l)
        scopes.append(selected)
    return max(scopes,key=lambda x:sum(bool(label(l)) for l in x))

def extract_details(lines,url):
    """Store source text, not a generated interpretation; omit unknown values."""
    result={}
    lines=[' '.join(str(l).split()) for l in lines if str(l).strip()]
    for i,line in enumerate(lines):
        if BOUNDARY.search(line):break
        hit=label(line)
        if not hit:continue
        field,inline=hit
        vals=[inline] if inline else []
        if not vals:
            for v in lines[i+1:i+4]:
                if label(v) or BOUNDARY.search(v) or GENERIC.fullmatch(v):break
                vals.append(v)
        value=' / '.join(v for v in vals if v and not GENERIC.fullmatch(v))[:600]
        if not value:continue
        result.setdefault(field,{'text':value,'url':url,'label':line[:120] if not inline else line[:len(line)-len(inline)].strip()[:120]})
    return result

def extract_notice(page,title,url):
    return extract_details(scope_for_title(page.lines(),title),url)

# Only the end of a labelled application interval may determine an exact cutoff.
END=re.compile(r'(?:~|～|–|—|부터| - )\s*(?:(20\d{2})\s*[.\-/년]\s*)?(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*(?:일|\.)?\s*(?:\([^)]{1,8}\)\s*)?(?:(오전|오후)\s*)?(\d{1,2})(?::(\d{2})|시(?:\s*(\d{1,2})\s*분)?)\s*(?:까지|마감)?',re.I)
def exact_domestic_cutoff(row,details):
    f=details.get('application')
    if not f:return None
    value=f['text']
    # Dates with unspecified foreign time zones, or multiple rounds, need review.
    if re.search(r'\b(?:UTC|GMT|PST|PDT|EST|EDT|CST|CET|AoE)\b|현지\s*시간|예선|본선|1차|2차',value,re.I):return None
    matches=list(END.finditer(value))
    if len(matches)!=1:return None
    m=matches[0];year,mo,day,ampm,h,minute,minute2=m.groups()
    try:
        expected=dt.date.fromisoformat(row['deadline'])
        if dt.date(int(year or expected.year),int(mo),int(day))!=expected:return None
        hour=int(h);mins=int(minute or minute2 or 0)
        if ampm:
            if not 1<=hour<=12:return None
            hour=hour%12+(12 if ampm=='오후' else 0)
        # 24:00 is not a valid same-day instant; leave it for human review.
        return dt.datetime.combine(expected,dt.time(hour,mins),dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
    except ValueError:return None

def explicit_total_prize(details):
    """Normalise only an explicitly labelled total cash amount; never convert currencies."""
    field=details.get('prizes')
    if not field:return None
    text=field['label']+' '+field['text']
    if not re.search(r'총\s*(?:상금|시상금)|prize pool|total (?:cash )?prizes',text,re.I):return None
    if re.search(r'~|～|이상|최대|up to|approximately|약\s|상품권|기프티콘|경품|현물|credits|vouchers?',text,re.I):return None
    # Only one monetary amount is allowed in the selected field.
    krw=list(re.finditer(r'(?<![\d.])(\d[\d,]*(?:\.\d+)?)\s*(억|만|천)?\s*원',field['text']))
    usd=list(re.finditer(r'(?:US\$|USD\s*\$?)\s*(\d[\d,]*(?:\.\d{1,2})?)(?![\d.])',field['text'],re.I))
    if len(krw)+len(usd)!=1:return None
    try:
        if krw:
            m=krw[0];amount=Decimal(m[1].replace(',',''))*{'억':100000000,'만':10000,'천':1000,None:1}[m[2]]
            if amount!=amount.to_integral_value():return None
            return {'currency':'KRW','amount':int(amount),'evidence':field['text'],'url':field['url']}
        amount=Decimal(usd[0][1].replace(',',''))
        return {'currency':'USD','amount':float(amount),'evidence':field['text'],'url':field['url']}
    except (InvalidOperation,ValueError):return None

def attachment_links(page,title,url):
    """Identify same-origin document links actually present in the title-scoped text.
    Link only: contents have not been parsed or verified.
    """
    scope=' '.join(scope_for_title(page.lines(),title))
    host=urlsplit(url).hostname
    result=[];seen=set()
    for href,label in page.links:
        label=' '.join(label.split())
        if not label or label not in scope or len(label)<4:continue
        full=urljoin(url,href);p=urlsplit(full)
        if p.scheme not in ('https','http') or p.hostname!=host or p.username or p.password:continue
        if not re.search(r'\.(?:pdf|hwp|hwpx|docx|xlsx|zip)(?:$|\?)',p.path+'?'+p.query,re.I) and not re.search(r'\.(?:pdf|hwp|hwpx|docx|xlsx|zip)$',label,re.I):continue
        if full in seen:continue
        seen.add(full);result.append({'title':label[:180],'url':full,'state':'not_parsed'})
        if len(result)>=10:break
    return result

def enrich_notice(row,page,url,details=None):
    details=extract_notice(page,row['title'],url) if details is None else details
    row['notice_details']=details
    row['notice_attachments']=attachment_links(page,row['title'],url)
    total=explicit_total_prize(details)
    if total:row['prize_total']=total
    if row.get('scope')!='global':
        cutoff=exact_domestic_cutoff(row,details)
        if cutoff:row['deadline_at']=cutoff
    return row
