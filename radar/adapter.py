"""Network access and source discovery."""
import re, time, urllib.parse as u, urllib.request as req, urllib.robotparser as robots
from .config import UA, AI, EVENT, BAD_TITLE
from .parser import Page, parse_detail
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
