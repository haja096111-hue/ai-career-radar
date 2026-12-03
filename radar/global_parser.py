"""English-language competition rules, evidence and exact deadline conversion."""
import re, datetime as dt
from zoneinfo import ZoneInfo
from .parser import ident
KST=ZoneInfo('Asia/Seoul')
AI=re.compile(r'\b(?:AI|artificial intelligence|machine learning|deep learning|LLM|generative AI|AI agents?|computer vision|neural networks?)\b',re.I)
WORK=re.compile(r'\b(?:submit|submission|prototype|source code|model|leaderboard|demo|project|solution)\b',re.I)
EVENT=re.compile(r'\b(?:hackathon|challenge|competition|contest|buildathon)\b',re.I)
MONTH=r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)'
DATE=rf'{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,\s*|\s+)20\d{{2}}'
ZONE=r'(?:Pacific Time|Eastern Time|Central Time|Mountain Time|Anywhere on Earth|AoE|UTC(?:[+-]\d{1,2}(?::\d{2})?)?|GMT(?:[+-]\d{1,2}(?::\d{2})?)?|PST|PDT|EST|EDT|CST|CDT|MST|MDT|KST|JST|CET|CEST|PT|ET)'
CLOCK=r'\d{1,2}:\d{2}(?:\s*[ap]\.?m\.?)?'
WHEN=re.compile(rf'(?P<date>{DATE})\s*(?:\(|@|at\s+)?\s*(?P<clock>{CLOCK})\s*(?P<zone>{ZONE})(?:\s*\))?',re.I)
ISO=re.compile(r'20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})')
ZONES={'pacific time':'America/Los_Angeles','pt':'America/Los_Angeles','eastern time':'America/New_York','et':'America/New_York','central time':'America/Chicago','mountain time':'America/Denver'}
OFFSETS={'pst':-8,'pdt':-7,'est':-5,'edt':-4,'cst':-6,'cdt':-5,'mst':-7,'mdt':-6,'kst':9,'jst':9,'cet':1,'cest':2,'aoe':-12,'anywhere on earth':-12,'utc':0,'gmt':0}
# Bare CST can mean China or Central Standard Time. Require explicit US context.
def to_kst(value):
    m=ISO.fullmatch(value.strip())
    if m:return dt.datetime.fromisoformat(m[0].replace('Z','+00:00')).astimezone(KST)
    m=WHEN.fullmatch(value.strip())
    if not m:raise ValueError('explicit time and timezone required')
    day=re.sub(r'(\d)(?:st|nd|rd|th)\b',r'\1',m['date'],flags=re.I).replace(',','')
    day=' '.join(day.split())
    date=None
    for f in ('%B %d %Y','%b %d %Y'):
        try:date=dt.datetime.strptime(day,f);break
        except ValueError:pass
    if date is None:raise ValueError('invalid date')
    clock=m['clock'].lower().replace('.','').replace(' ','')
    tm=dt.datetime.strptime(clock,'%I:%M%p' if clock.endswith(('am','pm')) else '%H:%M').time()
    naive=dt.datetime.combine(date.date(),tm)
    zone=m['zone'].lower()
    if zone in ('cst','cdt','mst','mdt'):raise ValueError('ambiguous short timezone')
    if zone in ZONES:
        tz=ZoneInfo(ZONES[zone]);a=naive.replace(tzinfo=tz,fold=0);b=naive.replace(tzinfo=tz,fold=1)
        if a.utcoffset()!=b.utcoffset():raise ValueError('ambiguous or nonexistent local time')
    elif zone in OFFSETS: a=naive.replace(tzinfo=dt.timezone(dt.timedelta(hours=OFFSETS[zone])))
    else:
        z=re.fullmatch(r'(?:utc|gmt)([+-])(\d{1,2})(?::(\d{2}))?',zone)
        if not z:raise ValueError('unknown timezone')
        hours=int(z[2]);minutes=int(z[3] or 0)
        if hours>14 or minutes>=60 or (hours==14 and minutes):raise ValueError('invalid UTC offset')
        a=naive.replace(tzinfo=dt.timezone(dt.timedelta(minutes=(1 if z[1]=='+' else -1)*(hours*60+minutes))))
    return a.astimezone(KST)
def clean(s):return ' '.join(s.replace('\u00a0',' ').replace('\u202f',' ').split())
def excerpt(text,match,limit=420):
    return text[max(0,match.start()-45):min(len(text),match.end()+limit)].strip()
def period(rules):
    # Do not confuse judging, announcement or event dates with submission dates.
    for m in re.finditer(r'\b(?:registration and submission period|registration & submission period|submission period|entry period|submission window|application period)\s*:',rules,re.I):
        section=rules[m.end():m.end()+520]
        matches=list(WHEN.finditer(section))
        if len(matches)<2:continue
        a,b=matches[:2]
        if not re.search(r'[–—-]|\bto\b|\bthrough\b|\buntil\b',section[a.end():b.start()],re.I):continue
        try:
            start,end=to_kst(a[0]),to_kst(b[0])
            if start<end and (end-start).days<=370:return start,end,a[0],b[0]
        except ValueError:continue
    return None
def eligibility(rules,overview):
    # A global label alone is insufficient. Check actual rules for allowed natural persons,
    # region exclusions and special participation conditions.
    text=rules
    # Bound to eligibility clauses, not prize/tax boilerplate.
    m=re.search(r'\b(?:eligibility|who may enter|who can participate|who is eligible)\b',text,re.I)
    if not m:
        m=re.search(r'\b(?:the hackathon is open to|the competition is open to)\b',text,re.I)
    if not m:return None,'공식 참가 자격 조항 미확인'
    scope=text[m.start():m.start()+10000]
    stop=re.search(r'\b(?:how to enter|how to participate|submission requirements|judging criteria)\b',scope[20:],re.I)
    if stop:scope=scope[:20+stop.start()]
    if re.search(r'\b(?:south korea|republic of korea)\b.{0,65}\b(?:not eligible|excluded|prohibited)\b|\b(?:excluding|except|not eligible|prohibited)\b.{0,220}\b(?:south korea|republic of korea)\b',scope,re.I):
        return None,'한국 참가 제한 확인'
    if re.search(r'\b(?:students? only|only (?:currently enrolled )?students?|must be (?:a |an )?(?:student|enrolled|employee|member of|resident of)|must (?:belong to|be affiliated with)|must be part of|partner network|MSP partner|teams? of (?:at least|minimum)|minimum (?:team size|of) [2-9]|teams? of [2-9](?:\s*[-–]\s*\d+)?\s+(?:members|people|participants)|no individual (?:entries|participants)|individuals? (?:are )?not eligible|in[- ]person (?:attendance|participation) (?:is )?required)\b',scope,re.I):
        return None,'소속·학생·팀 또는 현장 참가 제한'
    if re.search(r'\b(?:student hackathon|student-only|for (?:high school|college|university) students|MSP partner|AWS Partner Network|must attend in person)\b',overview,re.I):
        return None,'모집 페이지의 소속 또는 현장 제한'
    # Reject positive geographical whitelists unless Korea is explicitly included.
    if re.search(r'\b(?:only open to|open only to|residents? of only|must reside in|legal residents? of the United States|residents? of (?:India|Canada|the United Kingdom|Australia))\b',scope,re.I):
        if not re.search(r'\b(?:south korea|republic of korea)\b',scope,re.I):return None,'국가 제한 또는 허용국 확인 필요'
    # Restrict admission when a country whitelist or special class is stated.
    if re.search(r'\b(?:citizens?|residents?|nationals?) of (?:the )?(?:United States|USA|UK|India|Canada|Australia|European Union)\b',scope,re.I) and not re.search(r'\b(?:not open to|not eligible|excluding|except)\b',scope,re.I):return None,'국가 제한 재확인 필요'
    if re.search(r'\b(?:must be|only open to|restricted to)\s+(?:a\s+)?(?:professional|researcher|founder|startup|developer employed|registered company|organization|institution)\b',scope,re.I):return None,'특정 직무 또는 소속 제한'
    # Admission must be positive, not merely an exclusion referring to individuals.
    excluded=re.search(r'\b(?:is not open to|are not eligible|ineligible entrants)\b',scope,re.I)
    admission=scope[:excluded.start()] if excluded else scope
    person=re.search(r'\b(?:individuals? who (?:are|have|meet)|individual participants?|natural persons?|individuals? (?:or|and) teams?|participate (?:as an individual|individually|solo)|solo (?:participants|builders)|individual or team)\b',admission,re.I)
    global_m=re.search(r'\b(?:worldwide|all countries(?:/territories)?|any country|around the world|globally|all nationalities|south korea|republic of korea)\b',scope,re.I)
    # Devpost standard rules give individuals legal-age eligibility and a prohibited-country
    # list. Require explicit global scope on official overview as well, not silence.
    if not global_m:
        global_m=re.search(r'\b(?:all countries/territories|worldwide|all countries|around the world|global online|all nationalities)\b',overview,re.I)
    if not person or not global_m:return None,'한국 거주 개인의 허용 범위 또는 개인 참가 근거 부족'
    # "Korea" alone in excluded list is ambiguous; North Korea is not South Korea.
    exclusions=re.findall(r'(?:excluding|except|including, but not limited to|not eligible)[^.;]{0,2400}',scope,re.I)
    for clause in exclusions:
        if re.search(r'\b(?:South Korea|Republic of Korea)\b|(?<!North )(?<!South )\bKorea\b',clause,re.I):return None,'한국 관련 예외 조항 재확인 필요'
    return excerpt(admission,person,180),''
def inspect_global(page,rules,title,source,url,today):
    overview=clean(' '.join(page.lines()));rules_text=clean(' '.join(rules.lines()))
    if not title or not EVENT.search(title+' '+overview[:2000]) or not AI.search(title+' '+overview[:10000]):return None,'AI 대회 근거 부족'
    if re.search(r'\b(?:hackathon (?:has )?ended|submissions (?:are )?closed|registration (?:is )?closed|event (?:has been )?cancelled)\b',overview[:1800],re.I):return None,'종료·취소 표시'
    if re.search(r'\b(?:in[- ]person|on[- ]site|physical) (?:finals?|presentation|attendance|participation).{0,50}\b(?:required|mandatory|must)\b|\bmust (?:attend|travel|present) (?:in person|on site)\b',overview+' '+rules_text,re.I):return None,'소속·학생·팀 또는 현장 참가 제한'
    if not WORK.search(overview+' '+rules_text):return None,'제출물 근거 부족'
    online=re.search(r'\b(?:fully online|online\s*\|\s*public|online (?:event|hackathon|challenge|competition)|virtual (?:event|hackathon|challenge|competition)|100%\s*online|remote participation)\b',overview,re.I)
    if not online and any(clean(l).lower()=='online' for l in page.lines()):online=re.search(r'\bonline\b',overview,re.I)
    if not online:return None,'온라인 참여 근거 부족'
    eligible,reason=eligibility(rules_text,overview)
    if not eligible:return None,reason
    dates=period(rules_text)
    if not dates:return None,'공식 접수 기간 및 시간대 미확인'
    a,b,orig_a,orig_b=dates
    if b.date().isoformat()<today:return None,'마감 경과'
    ev=AI.search(overview)
    prize=re.search(r'(?:US\$|\$|€|£)\s*[\d,]+(?:\.\d{2})?\s+(?:in (?:total )?prizes|prize pool)',overview,re.I)
    return dict(id=ident(title),title=title,source=source,url=url,start=a.date().isoformat(),deadline=b.date().isoformat(),category='해커톤' if 'hackathon' in title.lower() else 'AI 개발·데이터',eligibility='공식 규정상 개인 참가 및 글로벌 허용 범위 근거 확인 (한국 제외 조항 미발견). 연령 등 세부 약관 확인 필요.',region='해외·온라인',verified=True,description='온라인 AI 프로젝트 또는 모델 제출 대회. 공식 규정에서 참가 자격과 접수 시간을 확인했습니다.',prize=prize[0] if prize else '',scope='global',online=True,korean_eligibility='supported_by_rules',eligibility_evidence=eligible,online_evidence=excerpt(overview,online,90),ai_evidence=excerpt(overview,ev,100) if ev else title,application_evidence=orig_a+' — '+orig_b,deadline_original=orig_b,deadline_at=b.isoformat(),start_at=a.isoformat(),rules_url=url.rstrip('/')+'/rules',verification_method='automatic'), ''
