"""Collection orchestration, persistence and validation."""
import json, re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from .config import SOURCES, SEEDS
from .parser import Page, parse_detail, now, ident
from .adapter import collect
from .schema import validate_dataset, atomic_write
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
def main(path=None):
    selftest()
    t=now().isoformat(timespec='seconds');today=t[:10];path=Path(path) if path is not None else Path(__file__).resolve().parents[1]/'site'/'data.json'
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
    all_failed=not any(x['ok'] for x in results)
    if all_failed:
        # Preserve last known good records on complete upstream outage.
        rows={**previous,**rows}
    unique={}
    for x in rows.values():
        key=dedup_key(x)
        if key not in unique or (not unique[key].get('verification') and x.get('verification')):unique[key]=x
    rows={x['id']:x for x in unique.values()}
    # Do not keep stale results after a failed source check. Verified manual entries expire automatically.
    for k,x in rows.items():
        x['first_seen']=previous.get(k,{}).get('first_seen',t)
        x['last_seen']=previous.get(k,{}).get('last_seen',t) if all_failed and k in previous else t
    data=dict(items=sorted(rows.values(),key=lambda x:(x['deadline'],x['title'])),updated=t,last_success=t if any(x['ok'] for x in results) else old.get('last_success'),added=sum(k not in previous for k in rows),results=results,sources=[dict(name=n,url=url) for n,url,_ in SOURCES])
    validate_dataset(data)
    atomic_write(path,data)
    print(f'{len(rows)} open verified notices; {sum(r["ok"] for r in results)}/{len(results)} source pages fetched')
