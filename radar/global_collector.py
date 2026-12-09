"""Live discovery with per-host robots checks; unqualified candidates remain review-only."""
import re,time
from urllib.parse import urlsplit,urljoin,urlunsplit
from .network import Client,origin,PolicyError,failure
from .source_types import html_page
from .render import render_html
from .adapter import structured_links
from .identity import canonical_url
from .global_parser import inspect_global,AI,EVENT,clean
from .apart_parser import inspect_apart
from .details import extract_notice,extract_details,enrich_notice

DEVHOST=re.compile(r'^[a-z0-9][a-z0-9-]{0,62}\.devpost\.com$')
RESERVED={'www.devpost.com','help.devpost.com','support.devpost.com','info.devpost.com','blog.devpost.com','api.devpost.com'}
def event_url(spec,base,href):
    if not href:return None
    try:
        p=urlsplit(urljoin(base,href))
        if p.scheme!='https' or p.username or p.password or p.port not in (None,443):return None
        host=p.hostname or ''
        if spec.global_kind=='devpost':
            if not DEVHOST.fullmatch(host) or host in RESERVED or p.path not in ('','/','/rules'):return None
            return 'https://'+host+'/'
        if origin(p.geturl())!=origin(spec.url) or not re.fullmatch(spec.pattern,p.path):return None
        if p.path.rstrip('/')==urlsplit(spec.url).path.rstrip('/'):return None
        if spec.name=='Kaggle' and p.path.split('/')[-1] in ('host','community','featured','active'):return None
        return urlunsplit(('https',host,p.path,'',''))
    except (ValueError,PolicyError):return None
def title_of(page,backup):
    heads=[clean(h) for h in page.head if len(clean(h))>=5 and not re.fullmatch(r'(?:overview|rules|prizes|eligibility|hackathons?|challenges?|competition|devpost|timeline)',clean(h),re.I)]
    if not heads:return backup[:180]
    # Prefer a matching title; otherwise first actual event heading rather than a card summary.
    matches=[h for h in heads if backup.lower() in h.lower() or h.lower() in backup.lower()]
    return min(matches,key=len)[:180] if matches else heads[0].split(' - Devpost')[0][:180]
def get_rules(spec,url,page,client):
    if spec.global_kind=='apart':return page,url
    if spec.global_kind=='devpost':target=url.rstrip('/')+'/rules'
    elif spec.global_kind=='driven':target=url.rstrip('/')+'/rules/'
    elif spec.global_kind=='aicrowd':target=url.rstrip('/')+'/challenge_rules'
    elif spec.name=='Kaggle':target=url.rstrip('/')+'/rules'
    else:
        target=None
        for href,label in page.links:
            if re.fullmatch(r'(?:official |competition |challenge )?(?:rules|terms and conditions|eligibility)',clean(label),re.I):
                u=urljoin(url,href)
                if origin(u)==origin(url):target=u;break
        if target is None:return page,url
    raw,enc,_=client.get(target)
    return html_page(raw,enc),target

def collect_global(spec,today,known=(),client_factory=Client):
    began=time.monotonic();candidates={};reviews=[];rows=[];observations={};errors=[]
    def add(base,href,title,prior=False):
        url=event_url(spec,base,href)
        if not url:return
        title=clean(str(title))[:220]
        if not title or len(title)<5 or re.search(r'^(?:learn more|view details|join hackathon|competition)$',title,re.I):return
        candidates.setdefault(url,(title,prior))
    for x in known:
        if sum(p for _,p in candidates.values())>=spec.known_limit:break
        add(spec.url,x.get('url'),x.get('title',''),True)
    for url,title in spec.seed_links:add(spec.url,url,title)
    listed=False
    try:
        client=client_factory(spec.url)
        # Lablab listing exceeds the normal HTML cap; scoped bounded exception.
        raw,enc,actual=client.get(spec.url,limit=6000000) if spec.name=='lablab.build' else client.get(spec.url)
        listed=True
        page=html_page(raw,enc)
        for href,title in page.links+list(structured_links(page.structured)):
            # Devpost list is specifically the AI category; other platforms may not label AI in titles.
            add(actual,href,title)
        if spec.render_js and not any(not prior for _,prior in candidates.values()):
            raw,enc,actual=render_html(actual,client);page=html_page(raw,enc)
            for href,title in page.links+list(structured_links(page.structured)):add(actual,href,title)
    except Exception as exc:errors.append('listing: '+str(exc)[:160])
    selected=list(candidates.items())[:spec.max_details]
    for url,(hint,prior) in selected:
        key=canonical_url(url)
        if time.monotonic()-began>120:
            observations[key]={'state':'deferred','reason':'global source time budget'}
            reviews.append(dict(title=hint,url=url,source=spec.name,reason='수집 시간 한도',status='review'));continue
        try:
            # Each event origin independently checks robots, SSL, and redirects.
            client=client_factory(url)
            raw,enc,_=client.get(url)
            page=html_page(raw,enc);title=title_of(page,hint)
            rules,rules_url=get_rules(spec,url,page,client)
            row,reason=(inspect_apart(page,title,spec.name,url,today) if spec.global_kind=='apart' else inspect_global(page,rules,title,spec.name,url,today))
            if row:
                row['rules_url']=rules_url
                details=extract_notice(page,row['title'],url)
                if rules_url!=url:
                    details.update(extract_details(rules.lines(),rules_url))
                rows.append(enrich_notice(row,page,url,details))
                observations[key]={'state':'confirmed'}
            else:
                # Ambiguity is not cancellation. Previously confirmed records will be marked stale.
                observations[key]={'state':'restricted' if reason in ('한국 참가 제한 확인','소속·학생·팀 또는 현장 참가 제한','모집 페이지의 소속 또는 현장 제한') else 'unparsed','reason':reason}
                reviews.append(dict(title=title,url=url,source=spec.name,reason=reason,status='review'))
        except Exception as exc:
            observations[key]=failure(exc)
            reviews.append(dict(title=hint,url=url,source=spec.name,reason='공식 상세·규정 접근 실패: '+str(exc)[:120],status='review'))
    for url,(hint,prior) in list(candidates.items())[spec.max_details:]:
        if prior:observations[canonical_url(url)]={'state':'deferred','reason':'candidate limit'}
    recognized=len(candidates)
    status='partial' if rows and (reviews or len(candidates)>len(selected) or errors) else 'ok' if rows else 'partial' if listed and recognized else 'layout_unknown' if listed else 'failed'
    summary=f'후보 {recognized}건 · 상세 확인 {len(selected)}건 · 검증 통과 {len(rows)}건 · 검토 보류 {len(reviews)}건'
    if len(candidates)>len(selected):summary+=' · 수집 한도 도달'
    if errors:summary+=' · '+errors[0]
    return dict(name=spec.name,ok=bool(rows) or (listed and recognized>0),count=len(rows),confirmed=len(rows),status=status,error=summary,observations=observations,review_candidates=reviews,group=spec.group,candidates=recognized),rows
