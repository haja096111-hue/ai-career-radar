"""Collect public contest notices, never news articles. Conservative eligibility checks."""
import datetime as dt, hashlib, json, re, time, urllib.parse as u, urllib.request as req, urllib.robotparser as robots
from html.parser import HTMLParser
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
KST=dt.timezone(dt.timedelta(hours=9))
UA='AI-Career-Radar'
SOURCES=[
 ('AI 라운지','https://www.ai-lounge.co.kr/support/c/contest',r'^/support/\d+/?$'),
 ('위비티','https://www.wevity.com/?c=find',r'[?&]gbn=view(?:ok)?(?:&|$)'),
 ('지콘테스트','https://gcontest.co.kr/front/index',r'/front/(?:m/)?comp/view/\d+'),
 ('486 STUDIO','https://contest.486studio.com/?q=&sort=deadline&status=open&type=',r'^/contests/\d{4}/[^/]+/?$'),
 ('콘테스트코리아','https://www.contestkorea.com/sub/list.php?int_gbn=1',r'/sub/view\.php\?.*str_no='),
 ('올콘','https://www.all-con.co.kr/',r'/view/contest/\d+'),
 ('씽굿','https://www.thinkcontest.com/thinkgood/index.do',r'/thinkgood/user/contest/view\.do\?'),
]
SEEDS=[
 dict(title='제2회 저상버스 인식개선 사진·AI 이미지 공모전',source='부산뇌병변복지관',url='https://www.ai-lounge.co.kr/support/198',start='2026-11-04',deadline='2026-12-04',eligibility='부산 거주 시민 누구나, 1인 최대 2점',region='부울경 언급',category='AI 이미지·디자인',description='저상버스와 교통약자 이동권을 주제로 AI 이미지 출품. 12월 4일 18시 마감.'),
 dict(title='2026 부산 미래 직업·평생교육 AI 영상 공모전',source='부산과학기술대학교·KNN',url='https://gcontest.co.kr/front/m/comp/view/38312',start='2026-11-09',deadline='2026-12-23',eligibility='부산의 미래 직업과 평생교육에 관심 있는 누구나, 개인 또는 팀',region='부울경 언급',category='AI 영상·숏폼',description='생성형 AI 활용 영상 1작품 제출.'),
 dict(title='2026 전 국민 AI 공모전 AI 불씨',source='세종사이버대학교',url='https://www.all-con.co.kr/view/contest/545236?device=pc',start='2026-11-23',deadline='2026-12-20',eligibility='대한민국 국민 누구나, 개인 또는 3인 이내 팀',region='전국·지역 제한 미기재',category='공모전',description='AI 창작물 및 일상 속 AI 활용 사례 출품.'),
]
AI=re.compile(r'(?<![A-Za-z])AI(?![A-Za-z])|인공지능|생성형|머신러닝|딥러닝|LLM|바이브\s*코딩',re.I)
EVENT=re.compile(r'공모전|경진대회|해커톤|콘테스트|챌린지|창작대회|아이디어톤|hackathon|challenge|자격시험|지원사업',re.I)
BAD_TITLE=re.compile(r'수상자\s*(발표|공개)|수상작\s*(발표|공개|전시)|성료|개최\s*결과|팀원\s*모집|교육생\s*모집|서포터즈|후기|보도자료|공모전\s*준비\s*중|교정\s*서비스')
PUBLIC=re.compile(r'누구나|제한\s*없음|일반인|전\s*국민|대한민국\s*국민|성인|직장인|개인\s*(?:또는|및|참가|응모|지원|접수)|1\s*인\s*(?:참가|응모|출품)')
SOLO=re.compile(r'개인|1\s*인|단독|누구나|제한\s*없음|일반인|전\s*국민|성인')
RESTRICT=re.compile(r'만\s*\d+\s*세\s*(?:이하|미만)|청소년\s*(?:만|대상|한정)|(?:대학(?:원)?생|재학생|초등학생|중학생|고등학생|학생|미성년자|임직원|회원|청년|예비창업자|기업|장애인|취업준비생|구직자|졸업생|외국인)\s*(?:만|한정|대상|이어야)|팀\s*(?:필수|단위로만|으로만)|(?:2|두|3|세|4|네)\s*(?:명|인)\s*이상|현직자\s*(?:제외|불가)|개인\s*(?:참가|응모)\s*불가')
LOCAL=re.compile(r'서울|경기|인천|대전|대구|광주|세종|충북|충남|전북|전남|강원|경북|제주|충청|전라|경상북도')
REGION=re.compile(r'부산|울산|경남|경상남도|부울경')
LABEL=re.compile(r'^(?:[●■◆▶○※\-]\s*)?(?:참가\s*(?:대상|자격|형태)|응모\s*(?:대상|자격|형태)|공모\s*(?:대상|자격)|지원\s*(?:대상|자격)|출품\s*자격|모집\s*대상|대상|응시\s*자격)\s*[:：]?\s*(.*)$')
NEXT=re.compile(r'^(?:[●■◆▶○※]\s*)?(?:접수\s*(?:기간|방법|일정)|공모\s*(?:주제|기간|일정|분야)|시상|상금|제출|심사|주최|문의|참가\s*방법|신청\s*(?:방법|기간)|홈페이지|유의사항)')
DATE=r'(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*(?:일|\.)?'
END=r'(?:(20\d{2})\s*[.\-/년]\s*)?(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*(?:일|\.)?'
RANGE=re.compile(DATE+r'\s*(?:\([^)]*\))?\s*(?:오전|오후)?\s*(?:\d{1,2}\s*[:시]\s*\d{0,2}(?:분)?)?\s*(?:~|～|–|—|부터| - )\s*'+END)
BLOCK=set('p div li tr td th h1 h2 h3 h4 h5 h6 br section article dl dt dd ul ol main header footer nav'.split())
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.parts=[]; self.links=[]; self.anchor=None; self.ignore=0; self.head=[]; self.heading=None
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in ('script','style','noscript','svg'): self.ignore+=1
        if self.ignore:return
        if tag in BLOCK:self.parts.append('\n')
        if tag=='a':self.anchor=[attrs.get('href',''),[]]
        if tag in ('h1','h2','h3','h4','h5','h6','title'):self.heading=[tag,[]]
    def handle_endtag(self,tag):
        if tag in ('script','style','noscript','svg'):self.ignore=max(0,self.ignore-1);return
        if self.ignore:return
        if tag=='a' and self.anchor:
            self.links.append((self.anchor[0],' '.join(self.anchor[1])));self.anchor=None
        if self.heading and tag==self.heading[0]:
            self.head.append(' '.join(self.heading[1]));self.heading=None
        if tag in BLOCK:self.parts.append('\n')
    def handle_data(self,data):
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
    if re.search(r'해커톤|hackathon|아이디어톤',t,re.I):return '해커톤'
    if re.search(r'영상|숏폼|영화|애니메이션|UCC',t,re.I):return 'AI 영상·숏폼'
    if re.search(r'이미지|그림|일러스트|디자인|포스터|사진|웹툰',t):return 'AI 이미지·디자인'
    if re.search(r'음악|작곡|콘텐츠|소설|글쓰기',t):return 'AI 음악·콘텐츠'
    if re.search(r'개발|데이터|코딩|모델|서비스|알고리즘',t):return 'AI 개발·데이터'
    if '자격' in t:return '자격증'
    if '지원사업' in t:return '지원사업'
    return '공모전'
def dates(lines):
    for i,line in enumerate(lines):
        if not re.search(r'접수\s*(?:기간|일정)|응모\s*기간|신청\s*기간|모집\s*기간|공모\s*기간|출품\s*기간|접수\s*20\d{2}',line):continue
        m=RANGE.search(' '.join(lines[i:i+3]))
        if not m:continue
        y,mo,d,ey,em,ed=m.groups()
        try:
            a=dt.date(int(y),int(mo),int(d));b=dt.date(int(ey or (int(y)+(int(em)<int(mo)))),int(em),int(ed))
            if a<=b and (b-a).days<=370:return a.isoformat(),b.isoformat()
        except ValueError:pass
    return None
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
    text=' / '.join(dict.fromkeys(vals))[:800]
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
    lines=page.lines()
    if re.search(r'AI\s*(?:사용|활용|생성)\s*(?:금지|불가)|생성형\s*AI.{0,35}(?:출품\s*불가|심사에서 제외)', ' '.join(lines)):return None
    period=dates(lines); eligible=eligibility(lines)
    if not period or not eligible or not period[0]<=today<=period[1]:return None
    if re.search(r'접수\s*(?:취소|종료\s*안내)|공모전\s*취소',title):return None
    region='부울경 언급' if REGION.search(title+' '+eligible) else '전국·지역 제한 미기재'
    prize=next((x[:120] for x in lines if re.match(r'^(?:총\s*상금|시상\s*규모|1등\s*상금)',x) and re.search(r'\d',x)),'')
    return dict(id=ident(title),title=title,source=source,url=url,start=period[0],deadline=period[1],eligibility=eligible,region=region,category=cat(title),description='',prize=prize,verified=True)
def download(url,rp):
    if not rp.can_fetch(UA,url):raise ValueError('robots.txt restricts access')
    request=req.Request(url,headers={'User-Agent':UA,'Accept':'text/html,application/xhtml+xml'})
    with req.urlopen(request,timeout=12) as response:
        if u.urlsplit(response.geturl()).hostname!=u.urlsplit(url).hostname:raise ValueError('unexpected redirect host')
        raw=response.read(3_000_001)
        if len(raw)>3_000_000:raise ValueError('page too large')
        encoding=response.headers.get_content_charset() or 'utf-8'
    p=Page();p.feed(raw.decode(encoding,errors='replace'));return p
def collect(spec,today):
    name,url,pattern=spec; rows=[]; errors=[]; candidates={}
    try:
        root=u.urlsplit(url); rp=robots.RobotFileParser();rp.set_url(root.scheme+'://'+root.netloc+'/robots.txt')
        try:
            with req.urlopen(req.Request(rp.url,headers={'User-Agent':UA}),timeout=8) as response:rp.parse(response.read(200000).decode('utf-8','replace').splitlines())
        except Exception as e:
            if getattr(e,'code',None)==404:rp.parse([])
            else:raise ValueError('robots.txt check failed: '+str(e))
        p=download(url,rp)
        for href,title in p.links:
            full=u.urljoin(url,href); q=u.urlsplit(full)
            if q.hostname!=root.hostname or not re.search(pattern,q.path+('?' +q.query if q.query else '')):continue
            title=re.sub(r'^(?:D-\d+|접수중|마감임박|예정)\s*','',title).strip()
            if AI.search(title) and EVENT.search(title) and not BAD_TITLE.search(title):candidates[full]=title[:200]
        for full,title in list(candidates.items())[:22]:
            try:
                time.sleep(.5)
                detail=download(full,rp)
                headings=[h.strip() for h in detail.head if AI.search(h) and EVENT.search(h) and not BAD_TITLE.search(h)]
                if headings:title=min(headings,key=len)[:200]
                row=parse_detail(detail,title,name,full,today)
                if row:rows.append(row)
            except Exception as e:errors.append(str(e)[:100])
        return dict(name=name,ok=True,count=len(rows),error=('후보 '+str(len(candidates))+'건; 상세 실패 '+str(len(errors))+'건') if candidates else '상세 링크 미확인 (동적 페이지 또는 공고 없음)'),rows
    except Exception as e:return dict(name=name,ok=False,count=0,error=str(e)[:160]),[]
def selftest():
    p=Page();p.feed('<h1>AI 그림 공모전</h1><p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 대한민국 국민 누구나, 개인 또는 팀</p><p>시상내역</p>')
    assert parse_detail(p,'AI 그림 공모전','test','https://example.org','2026-12-03')
    assert not parse_detail(p,'AI 그림 공모전','test','https://example.org','2026-12-21')
    assert not parse_detail(p,'AI 그림 공모전 수상자 발표','test','https://example.org','2026-12-03')
    p=Page();p.feed('<p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 대학생만</p>')
    assert not parse_detail(p,'AI 그림 공모전','test','https://example.org','2026-12-03')
def dedup_key(x):
    title=x['title']
    if 'AI 불씨' in title:return 'ai-bulssi-2026'
    if '미래 직업' in title and '평생교육' in title:return 'busan-career-video-2026'
    title=re.sub(r'^\s*\[[^\]]+\]\s*','',title)
    return re.sub(r'[\W_]+','',title.lower())+'|'+x['deadline']
def main():
    selftest()
    t=now().isoformat(timespec='seconds');today=t[:10];path=Path(__file__).parent/'site'/'data.json'
    old=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    previous={x['id']:x for x in old.get('items',[]) if x.get('verified') is True}
    rows={};results=[]
    for x in SEEDS:
        if x['start']<=today<=x['deadline']:
            row=dict(x,id=ident(x['title']),verified=True,prize='',verification='수동 공고 확인 2026-12-03')
            rows[row['id']]=row
    with ThreadPoolExecutor(max_workers=5) as pool:
        for result,found in pool.map(lambda s:collect(s,today),SOURCES):
            results.append(result)
            for x in found:
                rows.setdefault(x['id'],x)
    unique={}
    for x in rows.values():
        key=dedup_key(x)
        if key not in unique or (not unique[key].get('verification') and x.get('verification')):unique[key]=x
    rows={x['id']:x for x in unique.values()}
    # Do not keep stale results after a failed source check. Verified manual entries expire automatically.
    for k,x in rows.items():
        x['first_seen']=previous.get(k,{}).get('first_seen',t);x['last_seen']=t
    data=dict(items=sorted(rows.values(),key=lambda x:(x['deadline'],x['title'])),updated=t,last_success=t if any(x['ok'] for x in results) else old.get('last_success'),added=sum(k not in previous for k in rows),results=results,sources=[dict(name=n,url=url) for n,url,_ in SOURCES])
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(rows)} open verified notices; {sum(r["ok"] for r in results)}/{len(results)} source pages fetched')
if __name__=='__main__':main()
