"""Conservative labelled notice evidence. Unknown fields are never inferred."""
import re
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
 'application':r'접수\s*(?:기간|일정)|응모\s*기간|신청\s*기간|submission period|application period|registration period'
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
        result.setdefault(field,{'text':value,'url':url,'label':line[:120] if not inline else line[:max(0,line.find(inline))].strip()[:120]})
    return result

def extract_notice(page,title,url):
    return extract_details(scope_for_title(page.lines(),title),url)
