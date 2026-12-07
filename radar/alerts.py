"""Generate public-only change log and RSS after successful collection."""
import datetime as dt, hashlib, json, re, sys, os, tempfile
from pathlib import Path
from xml.etree.ElementTree import Element,SubElement,tostring
from email.utils import format_datetime
from urllib.parse import urlsplit
from .schema import validate_dataset

BASE='https://haja096111-hue.github.io/ai-career-radar/'
FIELDS={'deadline':'마감일','deadline_at':'마감 시각','start':'시작일','start_at':'시작 시각','status':'모집 상태','eligibility':'참가 조건','prize':'상금','freshness':'원문 확인 상태'}
TERMINAL={'closed','closed_explicit','cancelled','restricted'}
def safe_url(v):
    try:
        p=urlsplit(v)
        return v if p.scheme in ('http','https') and p.hostname and not p.username and not p.password else BASE
    except (ValueError,TypeError):return BASE
def clean(v):
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',str(v or ''))[:500]
def event(kind,key,title,detail,stamp,url=BASE,item_id=''):
    return dict(id=hashlib.sha256(json.dumps([kind,key,detail,stamp],ensure_ascii=False).encode()).hexdigest()[:32],kind=kind,title=clean(title),detail=clean(detail),at=stamp,url=safe_url(url),item_id=item_id)
def build(old,new,prior=None):
    validate_dataset(old);validate_dataset(new)
    stamp=new['updated'];now=dt.datetime.fromisoformat(stamp);day=now.date();events=[]
    index={a:x for x in old['items'] for a in [x['id'],*x.get('alias_ids',[])]}
    for x in new['items']:
        p=next((index[a] for a in [x['id'],*x.get('alias_ids',[])] if a in index),None)
        title=x['title'];key=x['id'];url=x['url']
        if not p:
            events.append(event('new',key,title,'신규 발견 · '+x['deadline'],stamp,url,key))
        else:
            changes=[label+': '+clean(p.get(k))+' → '+clean(x.get(k)) for k,label in FIELDS.items() if p.get(k)!=x.get(k)]
            if p.get('notice_details')!=x.get('notice_details'):changes.append('공고 세부 근거 변경')
            if changes:events.append(event('changed',key,title,' / '.join(changes),stamp,url,key))
        if x.get('status')=='open' and x.get('freshness')=='confirmed':
            days=(dt.date.fromisoformat(x['deadline'])-day).days
            if days in (0,1,3,7) and (not x.get('deadline_at') or dt.datetime.fromisoformat(x['deadline_at'])>now):
                # Stable per deadline/milestone, independent of multiple runs per day.
                e=event('deadline',key,title,f'D-{days} · {x["deadline"]}',stamp,url,key)
                e['id']=hashlib.sha256(f'{key}|{x["deadline"]}|{x.get("deadline_at","")}|{days}'.encode()).hexdigest()[:32];events.append(e)
    prev={r['name']:r for r in old.get('results',[])}
    for r in new.get('results',[]):
        p=prev.get(r['name'],{})
        if not r.get('ok') and (not p or p.get('ok') or p.get('status')!=r.get('status')):
            events.append(event('source',r['name'],r['name'],'수집 실패 또는 접근 제한 · '+clean(r.get('status')),stamp))
        elif r.get('ok') and p and not p.get('ok'):
            events.append(event('source',r['name'],r['name'],'접근 복구 · 공고 추출 성공 여부는 별도 확인',stamp))
    # Initial release records current public health, not a fictitious discovery history.
    health=dict(at=stamp,last_success=new.get('last_success'),configured=len(new.get('sources',[])),accessible=sum(bool(r.get('ok')) for r in new.get('results',[])),extracted=sum(r.get('count',0)>0 for r in new.get('results',[])),failed=[clean(r['name']) for r in new.get('results',[]) if not r.get('ok')])
    if not health['extracted']:
        events.append(event('health','no-extraction','수집 결과 점검','이번 실행에서 공고 추출 성공 출처 0곳 · 기존 데이터 유지',stamp))
    cutoff=now-dt.timedelta(days=30);merged={}
    for e in (prior or {}).get('events',[])+events:
        if not isinstance(e,dict) or not all(isinstance(e.get(k),str) for k in ('id','kind','title','detail','at','url','item_id')):continue
        try:
            if not cutoff<=dt.datetime.fromisoformat(e['at'])<=now:continue
        except (ValueError,TypeError):continue
        merged.setdefault(e['id'],e)
    return dict(version=1,updated=stamp,health=health,events=sorted(merged.values(),key=lambda e:e['at'],reverse=True)[:500])
def rss(data):
    root=Element('rss',version='2.0');ch=SubElement(root,'channel')
    for k,v in [('title','AI Career Radar 공개 공고 알림'),('link',BASE),('description','신규·변경·마감 및 수집 상태. 개인 정보 없음.'),('language','ko'),('lastBuildDate',format_datetime(dt.datetime.fromisoformat(data['updated'])))]:SubElement(ch,k).text=v
    for e in data['events']:
        item=SubElement(ch,'item')
        for k,v in [('title',e['title']),('link',safe_url(e['url'])),('description',e['detail']),('pubDate',format_datetime(dt.datetime.fromisoformat(e['at'])))]:SubElement(item,k).text=clean(v)
        SubElement(item,'guid',isPermaLink='false').text=e['id']
    return tostring(root,encoding='utf-8',xml_declaration=True)
def main():
    old,new=map(lambda p:json.loads(Path(p).read_text(encoding='utf-8')),sys.argv[1:3])
    path=Path('site/alerts.json');prior=json.loads(path.read_text(encoding='utf-8')) if path.exists() else None
    data=build(old,new,prior)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
        json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n');tmp_name=f.name
    os.replace(tmp_name,path)
    tmp=Path('site/feed.xml.tmp');tmp.write_bytes(rss(data));tmp.replace('site/feed.xml')
    h=data['health'];summary=f"## Radar collection health\n- Configured: {h['configured']}\n- Accessible: {h['accessible']}\n- Extracting: {h['extracted']}\n- Failed: {len(h['failed'])}\n- Public feed events: {len(data['events'])}\n"
    print(summary)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:f.write(summary)
    if not h['extracted']:print('::warning::No source extracted notices; historical catalog retained')
    elif h['failed']:print(f'::warning::{len(h["failed"])} source(s) failed; see public collection health')
if __name__=='__main__':main()
