"""Pure HTML and notice parsing; no network access."""
import datetime as dt, hashlib, re, json
from html.parser import HTMLParser
from .config import *
from .eligibility import clean_evidence,restriction_reason
KST=dt.timezone(dt.timedelta(hours=9))
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.parts=[]; self.links=[]; self.anchor=None; self.ignore=0; self.head=[]; self.heading=None; self.next_links=[]; self.structured=[]; self.ld=None; self.link_rel=None
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='script' and attrs.get('type','').lower()=='application/ld+json':self.ld=[]
        if tag in ('script','style','noscript','svg'): self.ignore+=1
        if self.ignore:return
        if tag in BLOCK:self.parts.append('\n')
        if tag=='a':
            self.anchor=[attrs.get('href',''),[]];self.link_rel=attrs.get('rel','')
        if tag=='link' and 'next' in attrs.get('rel','').lower().split():self.next_links.append(attrs.get('href',''))
        if tag in ('h1','h2','h3','h4','h5','h6','title'):self.heading=[tag,[]]
    def handle_endtag(self,tag):
        if tag=='script' and self.ld is not None:
            try:self.structured.append(json.loads(''.join(self.ld)))
            except (ValueError,TypeError):pass
            self.ld=None
        if tag in ('script','style','noscript','svg'):self.ignore=max(0,self.ignore-1);return
        if self.ignore:return
        if tag=='a' and self.anchor:
            label=' '.join(self.anchor[1]);self.links.append((self.anchor[0],label))
            if 'next' in (self.link_rel or '').lower().split() or label.strip().lower() in ('다음','다음 페이지','next','›','»','>'):self.next_links.append(self.anchor[0])
            self.anchor=None;self.link_rel=None
        if self.heading and tag==self.heading[0]:
            self.head.append(' '.join(self.heading[1]));self.heading=None
        if tag in BLOCK:self.parts.append('\n')
    def handle_data(self,data):
        if self.ld is not None:self.ld.append(data)
        if self.ignore:return
        s=' '.join(data.split())
        if not s:return
        self.parts.append(s+' ')
        if self.anchor:self.anchor[1].append(s)
        if self.heading:self.heading[1].append(s)
    def lines(self):return [s.strip() for s in ''.join(self.parts).splitlines() if s.strip()]
def now():return dt.datetime.now(KST)
def ident(t):return hashlib.sha256(re.sub(r'[\W_]+','',t.lower()).encode()).hexdigest()[:24]
def cat(t):
    if re.search(r'자격시험|자격증|AICE',t,re.I):return '자격증'
    if re.search(r'지원\s*사업',t):return '지원사업'
    if re.search(r'해커톤|hackathon|아이디어톤',t,re.I):return '해커톤'
    if re.search(r'영상|숏폼|영화|애니메이션|UCC',t,re.I):return 'AI 영상·숏폼'
    if re.search(r'이미지|그림|일러스트|디자인|포스터|사진|웹툰',t):return 'AI 이미지·디자인'
    if re.search(r'음악|작곡|콘텐츠|소설|글쓰기',t):return 'AI 음악·콘텐츠'
    if re.search(r'개발|데이터|코딩|모델|서비스|알고리즘',t):return 'AI 개발·데이터'

    return '공모전'
def dates_with_evidence(lines):
    for i,line in enumerate(lines):
        if not re.search(r'접수\s*(?:기간|일정)|응모\s*기간|신청\s*기간|모집\s*기간|공모\s*기간|출품\s*기간|접수\s*20\d{2}',line):continue
        m=RANGE.search(' '.join(lines[i:i+3]))
        if not m:continue
        y,mo,d,ey,em,ed=m.groups()
        try:
            a=dt.date(int(y),int(mo),int(d));b=dt.date(int(ey or (int(y)+(int(em)<int(mo)))),int(em),int(ed))
            if a<=b and (b-a).days<=370:return a.isoformat(),b.isoformat(),' '.join(lines[i:i+3])[:400]
        except ValueError:pass
    return None
def dates(lines):
    v=dates_with_evidence(lines)
    return v[:2] if v else None
def notice_scope(page,title):
    from .identity import normalize_title
    norm=normalize_title(title)
    blocks=[]
    for i,line in enumerate(page.lines()):
        if norm!=normalize_title(line):continue
        block=[]
        for s in page.lines()[i:i+180]:
            if block and re.match(r'^(?:관련|추천|인기|다른|최근 본)\s*(?:공모전|대회|활동)|^(?:합격\s*자소서|자기소개서\s*(?:예시|첨삭|작성)|합격\s*후기|추천\s*채용|채용\s*정보)',s):break
            block.append(s)
        blocks.append(block)
    return max(blocks,key=lambda b:(bool(dates(b)),bool(eligibility(b)),len(b)),default=[])
def eligibility(lines):
    vals=[]
    for i,line in enumerate(lines):
        m=LABEL.match(line)
        if not m:continue
        section=[m.group(1)]
        for l in lines[i+1:i+4]:
            if NEXT.match(l) or LABEL.match(l):break
            section.append(l)
        v=' '.join(section).strip(' :-')
        if v:vals.append(v[:350])
    text=clean_evidence(' / '.join(dict.fromkeys(vals)))[:800]
    if restriction_reason(text):return None
    if not PUBLIC.search(text) or not SOLO.search(text) or RESTRICT.search(text):return None
    if re.search(r'교육청.{0,60}(?:산하기관|소속)|학교\s*소속\s*구성원|(?:기관|학교|회사)\s*소속\s*(?:구성원|직원)',text):return None
    # Site-wide navigation is not evidence of open eligibility.
    if re.search(r'간편응모|신규가입|로그인 후 참여',text):
        text=re.sub(r'전체\s*간편응모\s*신규가입\s*/\s*전체\s*누구나\s*참여\s*로그인 후 참여\s*/?','',text).strip()
        if not PUBLIC.search(text) or not SOLO.search(text):return None
    # A list of target groups with no inclusive general category is not enough.
    if re.search(r'거주|지역|소재|재직|재학|주소|시민|도민',text) and LOCAL.search(text) and not re.search(r'전\s*국민|대한민국\s*국민|전국\s*누구나',text):return None
    # Exclude ambiguous limited groups and unverified age conditions.
    if re.search(r'청소년|초[·중고\s]*등학생|대학(?:원)?생|재학생|청년|예비창업자|임직원|장애인|취업준비생|구직자',text) and not re.search(r'누구나|제한\s*없음|일반인|전\s*국민|대한민국\s*국민',text):return None
    if re.search(r'만\s*\d+\s*세|연령',text) and not re.search(r'만\s*(?:14|15|16|17|18|19)\s*세\s*이상',text):return None
    return text[:280]
def parse_detail(page,title,source,url,today):
    title=title.strip()
    if not (AI.search(title) and EVENT.search(title)) or BAD_TITLE.search(title):return None
    lines=notice_scope(page,title)
    if not lines:return None
    if re.search(r'AI\s*(?:사용|활용|생성)\s*(?:금지|불가)|생성형\s*AI.{0,35}(?:출품\s*불가|심사에서 제외)', ' '.join(lines)):return None
    period=dates_with_evidence(lines); eligible=eligibility(lines)
    if not period or not eligible or not period[0]<=today<=period[1]:return None
    if re.search(r'접수\s*(?:취소|종료\s*안내)|공모전\s*취소',title):return None
    region='부울경 언급' if REGION.search(title+' '+eligible) else '전국·지역 제한 미기재'
    prize=next((x[:120] for x in lines if re.match(r'^(?:총\s*상금|시상\s*규모|1등\s*상금)',x) and re.search(r'\d',x)),'')
    return dict(id=ident(title),title=title,source=source,url=url,start=period[0],deadline=period[1],eligibility=eligible,region=region,category=cat(title),description='',prize=prize,verified=True,ai_evidence=lines[0][:220],application_evidence=period[2],evidence_origin={'url':url,'method':'matched_notice'})

def inspect_detail(page,title,source,url,today):
    """Lifecycle-aware detail validation. Explicit status must come from a matching notice."""
    title=title.strip()
    if not AI.search(title) or not EVENT.search(title):
        return None,{'state':'unparsed','reason':'AI contest title not confirmed'}
    lines=page.lines()
    matched=[h for h in page.head if AI.search(h) and EVENT.search(h)]
    from .identity import normalize_title
    norm=normalize_title(title)
    cancel=re.compile(r'(?:개최|공모전|대회|접수)\s*(?:취소|중단)\s*(?:안내|공지|되었습니다)?')
    for h in matched:
        clean=normalize_title(cancel.sub('',h))
        if (norm in normalize_title(h) or (len(clean)>=10 and clean in norm)) and cancel.search(h):
            return None,{'state':'cancelled','reason':h[:200]}
    # Terminal evidence must be near the matching detail title, not a related listing.
    at=next((i for i,line in enumerate(lines) if norm and norm==normalize_title(line)),None)
    scope=[]
    if at is not None:
        for line in lines[at:at+100]:
            if re.match(r'^(?:관련|추천|인기|다른|최근 본)\s*공모전',line):break
            scope.append(line)
    for i,line in enumerate(scope):
        if re.fullmatch(r'(?:접수\s*상태|공모\s*상태|대회\s*상태)\s*[:：]?',line) and i+1<len(scope):line+=' '+scope[i+1]
        m=re.fullmatch(r'(?:접수\s*상태|공모\s*상태|대회\s*상태)\s*[:：]?\s*(취소|접수\s*종료|마감|중단)',line)
        if m:
            return None,{'state':'cancelled' if m.group(1) in ('취소','중단') else 'closed_explicit','reason':line}
    period=dates(notice_scope(page,title))
    if not period:
        return None,{'state':'unparsed','reason':'application period not confirmed'}
    row=parse_detail(page,title,source,url,period[0])
    if row:
        return row,{'state':'confirmed'}
    if re.search(r'AI\s*(?:사용|활용|생성)\s*(?:금지|불가)|생성형\s*AI.{0,35}(?:출품\s*불가|심사에서 제외)', ' '.join(scope)):
        return None,{'state':'restricted','reason':'AI use prohibited by notice'}
    for i,line in enumerate(scope):
        m=LABEL.match(line)
        if m:
            value=m.group(1) or (scope[i+1] if i+1<len(scope) else '')
            if restriction_reason(value) or RESTRICT.search(value) or re.search(r'학교\s*소속\s*구성원|교육청.{0,60}(?:산하기관|소속)',value):
                return None,{'state':'restricted','reason':value[:200]}
    return None,{'state':'unparsed','reason':'eligibility or submission requirements not confirmed'}
