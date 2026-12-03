import datetime as dt, email.utils, hashlib, html, json, re, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
KST=dt.timezone(dt.timedelta(hours=9))
SOURCES=[('DACON','공모전','https://dacon.io/competitions'),('DAKER','해커톤','https://daker.ai/'),('AI Factory','공모전','https://aifactory.space/ko/competition'),('전국민 AI 경진대회','공모전','https://aichallenge4all.or.kr/'),('공공데이터포털','공모전','https://www.data.go.kr/'),('링커리어','공모전','https://linkareer.com/'),('위비티','공모전','https://www.wevity.com/'),('부산정보산업진흥원','공모전','https://www.busanit.or.kr/'),('부산창업포털','지원사업','https://www.busanstartup.kr/'),('K-Startup','지원사업','https://www.k-startup.go.kr/'),('기업마당','지원사업','https://www.bizinfo.go.kr/'),('중소벤처기업부','지원사업','https://www.mss.go.kr/'),('AICE','자격증','https://aice.study/certi/examSchedule'),('데이터자격검정','자격증','https://www.dataq.or.kr/'),('Q-Net','자격증','https://www.q-net.or.kr/'),('Microsoft Learn','자격증','https://learn.microsoft.com/ko-kr/credentials/'),('AWS Certification','자격증','https://aws.amazon.com/certification/'),('Google Cloud','자격증','https://cloud.google.com/learn/certification')]
QUERIES=[('AI 공모전','공모전','AI 공모전 모집'),('인공지능 경진대회','공모전','인공지능 경진대회 참가 모집'),('공공데이터 공모전','공모전','공공데이터 AI 창업경진대회'),('AI 해커톤','해커톤','AI 해커톤 참가 모집'),('부울경 AI','해커톤','부산 울산 경남 AI 해커톤 공모전'),('AI 자격증','자격증','AI 자격증 시험 접수 AICE'),('데이터 자격','자격증','ADsP SQLD 빅데이터분석기사 시험 일정'),('클라우드 AI 자격','자격증','AWS Microsoft Google AI 자격증 시험'),('AI 창업지원','지원사업','AI 예비창업자 지원사업 모집'),('부산 창업지원','지원사업','부산 AI 창업 지원사업 모집'),('예비창업','지원사업','예비창업패키지 창업중심대학 모집'),('DACON 소식','공모전','site:dacon.io AI 경진대회'),('DAKER 소식','해커톤','site:daker.ai 해커톤 AI'),('정부 AI 공고','지원사업','site:k-startup.go.kr AI 창업 모집'),('지역 AI 공고','공모전','site:busanit.or.kr AI 공모전 해커톤')]
def stamp(): return dt.datetime.now(KST).isoformat(timespec='seconds')
def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s or ''))).strip()
def safeurl(s):
    try:
        p=urllib.parse.urlparse(s); return s if p.scheme in ('https','http') and p.hostname else ''
    except ValueError: return ''
def rss_url(q): return 'https://news.google.com/rss/search?'+urllib.parse.urlencode({'q':q+' when:60d','hl':'ko','gl':'KR','ceid':'KR:ko'})
def dateval(s):
    try: return email.utils.parsedate_to_datetime(s).astimezone(KST).date().isoformat()
    except Exception:
        try: return dt.date.fromisoformat(s[:10]).isoformat()
        except Exception: return ''
def category(t,default):
    if re.search('해커톤|hackathon|아이디어톤',t,re.I): return '해커톤'
    if re.search('자격증|자격시험|자격검정|AICE|ADsP|SQLD|빅데이터분석기사',t,re.I): return '자격증'
    if re.search('공모전|경진대회|챌린지|challenge|콘테스트',t,re.I): return '공모전'
    if re.search('지원사업|창업패키지|창업중심대학|사업화|예비창업',t,re.I): return '지원사업'
    return default
def parse_rss(raw,label,default,official=False):
    root=ET.fromstring(raw); out=[]
    for item in root.findall('.//item')[:100]:
        title=clean(item.findtext('title')); link=safeurl((item.findtext('link') or '').strip()); desc=clean(item.findtext('description'))[:450]; src=clean(item.findtext('source')) or label
        if not title or not link: continue
        if title.endswith(' - '+src): title=title[:-len(src)-3]
        if official and not re.search(r'AI|인공지능|디지털|예비창업|창업패키지|창업중심대학|기술창업',title+' '+desc,re.I): continue
        if not official and not re.search(r'공모|경진|해커톤|아이디어톤|챌린지|challenge|자격|시험|AICE|ADsP|SQLD|창업|지원사업|사업화|모집',title,re.I): continue
        cat=category(title,default); region='부울경 언급' if re.search('부산|울산|경남|경상남도|부울경',title) else '지역 미확인'
        normalized=re.sub(r'[^\w]','',title.lower()); ident=hashlib.sha256((normalized or link).encode()).hexdigest()[:24]
        out.append(dict(id=ident,title=title,category=cat,source=src,url=link,description=desc,published=dateval(item.findtext('pubDate') or ''),region=region))
    return out
def fetch(spec):
    label,cat,url,official=spec
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'AI-Career-Radar/1.0 (personal RSS reader)','Accept':'application/rss+xml, application/xml, text/xml, */*'})
        with urllib.request.urlopen(req,timeout=15) as r: raw=r.read(4_000_001)
        if len(raw)>4_000_000: raise ValueError('response too large')
        rows=parse_rss(raw,label,cat,official); return {'name':label,'ok':True,'count':len(rows),'error':''},rows
    except Exception as e: return {'name':label,'ok':False,'count':0,'error':str(e)[:180]},[]
def main():
    path=Path(__file__).parent/'site'/'data.json'
    old=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'items':[]}
    items={x['id']:x for x in old['items']}; results=[]; t=stamp(); added=0
    specs=[(n,c,rss_url(q),False) for n,c,q in QUERIES]+[('중기부 사업공고 RSS','지원사업','https://mss.go.kr/rss/smba/board/310.do',True)]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for result,rows in pool.map(fetch,specs):
            results.append(result)
            for row in rows:
                ident=row['id']; prev=items.get(ident)
                if not prev: added+=1
                items[ident]=dict(row,first_seen=prev['first_seen'] if prev else t,last_seen=t)
    ordered=sorted(items.values(),key=lambda x:(x['first_seen'],x['published']),reverse=True)[:1500]
    data=dict(items=ordered,updated=t,last_success=t if any(r['ok'] for r in results) else old.get('last_success'),added=added,results=results,sources=[dict(name=n,category=c,url=u) for n,c,u in SOURCES])
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{added} new; {sum(r["ok"] for r in results)}/{len(results)} feeds successful')
    if not any(r['ok'] for r in results): print('::warning::All feeds failed; existing results preserved')
if __name__=='__main__': main()
