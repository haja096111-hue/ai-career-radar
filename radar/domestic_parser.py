"""Conservative domestic notice parser. No date inference from event or submission end alone."""
import re, datetime as dt
from .config import AI, EVENT, BAD_TITLE, PUBLIC, SOLO, RESTRICT, REGION, LOCAL
from .parser import ident, cat, dates, inspect_detail
from .identity import normalize_title
from .eligibility import clean_evidence,restriction_reason

AI_WORD=re.compile(AI.pattern+r'|AICE|ChatGPT|챗GPT|생성형\s*인공지능|인공\s*지능|AI\s*에이전트',re.I)
CONTEST=re.compile(EVENT.pattern+r'|AICE.{0,30}(?:정기시험|자격시험|시험\s*접수)|지원\s*사업|공모(?:\s|$)|경진\s*대회|해커톤|contest|competition',re.I)
EXCLUDED=re.compile(BAD_TITLE.pattern+r'|연습용|연습\s*대회|공모전\s*개최\s*문의|참가\s*후기|수상\s*후보작|국민\s*심사|당첨자|댓글\s*이벤트|설문\s*이벤트|수요\s*조사|테스트\s*(?:대회|태스크)',re.I)
CLOSED=re.compile(r'조기\s*(?:종료|마감)|선착\s*마감|접수\s*(?:마감\s*완료|종료\s*안내|종료되었습니다)')
ALLOW_AI=re.compile(r'(?:AI|인공지능|생성형\s*AI|ChatGPT|챗GPT).{0,30}(?:활용|사용|기반|개발|제작|모델|기술|도구|허용|가능)',re.I)
PROHIBIT=re.compile(r'(?:AI|인공지능|생성형\s*AI).{0,28}(?:사용\s*금지|활용\s*금지|사용\s*불가|활용\s*불가|출품\s*불가|심사\s*제외)|AI\s*기반\s*이미지.{0,20}제외',re.I)
SUBMIT=re.compile(r'제출|출품|작품|기획안|기획서|제안서|프로토타입|모델\s*개발|리더보드|알고리즘|서비스\s*개발|영상\s*제작|아이디어\s*공모|결과물',re.I)
AGE_OR_GROUP=re.compile(r'만\s*\d+\s*세\s*(?:이하|미만)|\d+\s*[~～-]\s*\d+\s*세|(?:청년|청소년|학생|재학생|대학(?:원)?생|임직원|예비창업자|취업준비생|구직자|창업기업|기업|외국인)\s*(?:만|한정|대상|필수)|(?:팀\s*필수|팀으로만|팀\s*단위로만|개인\s*(?:참가|응모)\s*불가)|(?:2|3|4|5|두|세|네)\s*(?:명|인)\s*이상')
LABEL=re.compile(r'^\s*(?:[○●■□◆▶※·\-]|\d+[.)])?\s*(?:[\[(])?\s*(?:참가\s*(?:자격|대상|형태)|응모\s*(?:자격|대상)|공모\s*(?:대상|자격)|신청\s*(?:대상|자격)|모집\s*(?:대상|자격)|지원\s*(?:대상|자격)|출품\s*자격|대회\s*참가자격|참여\s*대상|응시\s*(?:자격|대상)|대상)\s*(?:[\])])?\s*[:：]?\s*(.*)$')
PERIOD=re.compile(r'^\s*(?:[○●■□◆▶※·\-]|\d+[.)])?\s*(?:[\[(])?\s*(?:참가\s*신청\s*(?:기간|일정)|참가\s*접수\s*(?:기간|일정)|접수\s*(?:기간|일정|일)|응모\s*기간|신청\s*기간|모집\s*기간|공모\s*기간|출품\s*기간|참가\s*신청|참가자\s*모집|시험\s*접수\s*(?:기간|일정)|접수\s*일정)\s*(?:[\])])?\s*[:：]?\s*(.*)$')
STOP=re.compile(r'^\s*(?:[○●■□◆▶※·\-]|\d+[.)])?\s*(?:[\[(])?\s*(?:주최|주관|운영|문의|시상|상금|공모\s*(?:주제|분야|내용)|대회\s*(?:주제|일정|소개|규칙)|접수\s*(?:방법|기간|일정)|참가\s*방법|제출\s*(?:방법|서류|형식)|심사|유의사항|신청\s*(?:방법|기간)|[관련추천인기]\s*공모전)')
DATE=re.compile(r'(20\d{2})\s*(?:[.\-/년])\s*(\d{1,2})\s*(?:[.\-/월])\s*(\d{1,2})\s*(?:일|\.)?')
PAIR=re.compile(r'(?:\s*\([^)]{1,8}\))?\s*(?:(?:오전|오후)?\s*\d{1,2}(?::\d{2}|시(?:\s*\d{1,2}분)?))?\s*(?:~|～|–|—|부터| - )\s*(?:(20\d{2})\s*[.\-/년]\s*)?(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*(?:일|\.)?')
def candidate(title,broad=False):
    return bool(CONTEST.search(title) and not EXCLUDED.search(title) and (broad or AI_WORD.search(title)))
def strip_heading(s):
    return re.sub(r'^\s*(?:D-\d+|접수중|모집중|진행중|NEW)\s*','',s,flags=re.I).strip()
def matched_scope(page,title):
    lines=page.lines()
    n=normalize_title(title)
    if len(n)<6:return []
    positions=[i for i,l in enumerate(lines) if normalize_title(l)==n]
    if not positions:
        # Detail heading may be a prefix of a card with schedule/organizer appended.
        for i,l in enumerate(lines):
            k=normalize_title(l)
            if len(k)>=12 and (n.startswith(k) or k.startswith(n)) and candidate(l,True):
                positions.append(i);break
    if not positions:return []
    # A title may be repeated in the HTML title/nav. Use the scope with the strongest application evidence.
    blocks=[]
    for i in positions:
        block=[]
        for l in lines[i:i+180]:
            if len(block)>1 and re.match(r'^(?:관련|추천|인기|다른|최근 본)\s*(?:공모전|대회|활동)|^(?:합격\s*자소서|자기소개서\s*(?:예시|첨삭|작성)|합격\s*후기|추천\s*채용|채용\s*정보|커뮤니티\s*인기글)',l):break
            block.append(l)
        blocks.append(block)
    return max(blocks,key=lambda b:sum(bool(PERIOD.match(l) or LABEL.match(l)) for l in b))
def labelled_period(lines):
    for i,l in enumerate(lines):
        m=PERIOD.match(l)
        if not m:continue
        s=m.group(1)
        for v in lines[i+1:i+4]:
            if STOP.match(v) or LABEL.match(v):break
            s+=' '+v
        a=DATE.search(s)
        if not a:continue
        b=PAIR.match(s,a.end())
        if not b:continue
        try:
            y,mo,d=map(int,a.groups());ey,em,ed=b.groups()
            start=dt.date(y,mo,d);end=dt.date(int(ey or y+(int(em)<mo)),int(em),int(ed))
            if start<=end and (end-start).days<=370:return start.isoformat(),end.isoformat(),s[:250]
        except ValueError:pass
    return None
def eligibility_text(lines):
    sections=[]
    for i,l in enumerate(lines):
        m=LABEL.match(l)
        if not m:continue
        s=m.group(1)
        if not s:
            for v in lines[i+1:i+4]:
                if STOP.match(v) or LABEL.match(v) or PERIOD.match(v):break
                s+=' '+v
        else:
            for v in lines[i+1:i+3]:
                if STOP.match(v) or LABEL.match(v) or PERIOD.match(v):break
                if re.search(r'개인|팀\s*구성|연령|나이|거주|제한|참가\s*불가|응모\s*불가|만\s*\d+\s*세',v):s+=' '+v
                else:break
        s=s.strip()
        if s:sections.append(s[:350])
    return clean_evidence(' / '.join(dict.fromkeys(sections)))
def professional_only(text):
    return bool(re.search(r'(?:전문가|전문\s*인력|전문\s*자격\s*보유자)\s*(?:누구나|만|한정|대상|참여\s*가능|참가\s*가능)',text) and not re.search(r'일반인|전\s*국민|대한민국\s*국민|국민\s*누구나|자격\s*제한\s*없음',text))
def labelled_eligibility(lines):
    text=eligibility_text(lines)
    if professional_only(text) or restriction_reason(text):return None
    if not text or RESTRICT.search(text) or AGE_OR_GROUP.search(text):return None
    general=bool(re.search(r'누구나|제한\s*없음|전\s*국민|대한민국\s*국민|일반인|일반\s*개발자|성인|직장인',text))
    if not general:return None
    if not (SOLO.search(text) or re.search(r'일반\s*개발자|직장인|개인',text)):return None
    # Region mentioned as organizer/venue is not a restriction; explicit residency is.
    if re.search(r'거주|주소지|지역\s*주민|시민|도민|재직|재학',text) and (LOCAL.search(text) or REGION.search(text)) and not re.search(r'전\s*국민|대한민국\s*국민|전국\s*누구나',text):return None
    if re.search(r'청년|학생|재학생|청소년|예비창업자|취업준비생|구직자|임직원',text) and not re.search(r'일반인|일반\s*개발자|전\s*국민|대한민국\s*국민|직장인',text):
        return None
    if re.search(r'만\s*\d+\s*세|연령',text) and not re.search(r'만\s*(?:14|15|16|17|18|19)\s*세\s*이상',text):return None
    return text[:400]
def inspect_domestic(page,title,source,url,today):
    title=strip_heading(title)
    if CLOSED.search(title):return None,{'state':'closed_explicit','reason':title[:200]}
    if not candidate(title,True):return None,{'state':'unparsed','reason':'contest title not confirmed'}
    scope=matched_scope(page,title)
    if not scope:return None,{'state':'unparsed','reason':'matching detail title not found'}
    body=' '.join(scope[1:])
    if CLOSED.search(' '.join(scope[:8])):return None,{'state':'closed_explicit','reason':'early closure in notice header'}
    if restriction_reason(eligibility_text(scope)):return None,{'state':'restricted','reason':restriction_reason(eligibility_text(scope))}
    if professional_only(eligibility_text(scope)):return None,{'state':'restricted','reason':'전문가 대상 참가 자격 — 일반인 참여 근거 없음'}
    if PROHIBIT.search(body):return None,{'state':'restricted','reason':'AI restrictions in notice'}
    ai_line=next((l for l in scope[1:] if ALLOW_AI.search(l) and (SUBMIT.search(l) or re.search(r'^(?:공모|출품|응모|작품|제출|대회)\s*(?:주제|분야|내용|조건|요건|방법|형식)',l)) and not re.search(r'자기소개서|자소서|졸업논문|직무역량|합격\s*후기',l)),None)
    if not AI_WORD.search(title) and not ai_line:return None,{'state':'unparsed','reason':'AI use not evidenced in the actual submission or contest theme'}
    if not SUBMIT.search(body) and not (cat(title)=='자격증' and re.search(r'시험\s*(?:일정|일시|응시)|응시료|검정',body)):return None,{'state':'unparsed','reason':'no evaluated submission evidence'}
    period=labelled_period(scope)
    eligible=labelled_eligibility(scope)
    if not period or not eligible:return None,{'state':'unparsed','reason':'application window or general individual eligibility not evidenced'}
    ai_evidence=title[:220] if AI_WORD.search(title) else ai_line[:220]
    prize=next((l[:150] for l in scope if re.search(r'총\s*(?:상금|시상금)|시상\s*규모|상품권|기프티콘',l) and re.search(r'\d',l)),'')
    region='부울경 언급' if REGION.search(title+' '+eligible) else '전국·지역 제한 미기재'
    row=dict(id=ident(title),title=title,source=source,url=url,start=period[0],deadline=period[1],eligibility=eligible,region=region,category=cat(title),description='',prize=prize,verified=True,ai_evidence=ai_evidence,application_evidence=period[2],evidence_origin={'url':url,'method':'matched_notice'})
    return row,{'state':'confirmed'}
