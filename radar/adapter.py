"""Per-source discovery, direct rechecks and bounded pagination."""
import re
from urllib.parse import urljoin,urlsplit,urldefrag,parse_qs
from .config import AI,EVENT,BAD_TITLE
from .identity import canonical_url,normalize_title
from .network import Client, origin, failure, PolicyError
from .source_types import descriptor, list_links, html_page
from .parser import inspect_detail
from .render import render_html
from .details import enrich_notice
from .domestic_parser import candidate,inspect_domestic

def safe_link(base,href,spec,detail=False):
    if not href:return None
    url=urldefrag(urljoin(base,href))[0]
    try:
        if origin(url)!=origin(spec.url):return None
    except (ValueError,PolicyError):return None
    p=urlsplit(url)
    if detail and not re.search(spec.pattern,p.path+('?' +p.query if p.query else '')):return None
    return url

def clean_title(title):
    return re.sub(r'^(?:D-\d+|접수중|마감임박|예정)\s*','',title).strip()[:220]

def relevant(title,spec=None):
    if spec and spec.broad:return candidate(title,True)
    return bool(AI.search(title) and EVENT.search(title) and not BAD_TITLE.search(title))

def structured_links(values):
    """Public JSON-LD ItemList/Event data; does not execute page scripts."""
    for obj in values:
        if isinstance(obj,list):yield from structured_links(obj);continue
        if not isinstance(obj,dict):continue
        t=obj.get('@type','')
        types=t if isinstance(t,list) else [t]
        if any(x in ('Event','ListItem','Competition','EducationEvent','Hackathon') for x in types):
            it=obj.get('item',obj)
            if isinstance(it,dict):
                yield (it.get('url') or it.get('@id') or '',it.get('name') or obj.get('name') or '')
        for k in ('@graph','itemListElement'):
            if k in obj:yield from structured_links([obj[k]])

def pagination_links(spec,base,links,next_links):
    # Explicit next links or numbered links on the listing path, never arbitrary navigation.
    path=urlsplit(spec.url).path.rstrip('/')
    candidates=list(next_links)
    for href,label in links:
        if re.fullmatch(r'\s*\d{1,3}\s*',label or ''):
            u=safe_link(base,href,spec)
            if not u:continue
            p=urlsplit(u)
            if p.path.rstrip('/')==path and any(k.lower() in ('page','p','gp','pageno','pageindex','page_no','currentpage') for k in parse_qs(p.query)):
                candidates.append(href)
    out=[]
    for href in candidates:
        u=safe_link(base,href,spec)
        if not u or safe_link(base,href,spec,True):continue
        if urlsplit(u).path.rstrip('/')!=path:continue
        if u not in out:out.append(u)
    return out

def collect(spec,today,known=(),client_factory=Client):
    spec=descriptor(spec)
    client=client_factory(spec.url)
    name=spec.name;rows=[];observations={};candidates={};errors=[]
    visited=[];queue=[spec.url];recognized=0;list_errors=0;listed=False;structured_count=0;known_count=0;rendered=0
    # Recheck known source URLs first, including notices absent from the new list.
    prior={}
    for item in known:
        url=safe_link(spec.url,item.get('url'),spec,True)
        if url and item.get('title'):prior[canonical_url(url)]=(url,item['title'])
    for key,(url,title) in list(prior.items())[:spec.known_limit]:
        candidates[key]=(url,title,True)
        known_count+=1
    # Curated discovery pages may link to the target host; each origin uses its own robots-aware client.
    for url,title in spec.seed_links:
        full=safe_link(spec.url,url,spec,True)
        if full:candidates.setdefault(canonical_url(full),(full,title,False))
    external_count=0
    for discovery in spec.discovery_urls:
        try:
            dc=client_factory(discovery)
            raw,enc,actual=dc.get(discovery)
            page=html_page(raw,enc)
            for href,title in page.links+list(structured_links(page.structured)):
                full=safe_link(actual,href,spec,True)
                if not full:continue
                title=clean_title(str(title))
                if relevant(title,spec):
                    candidates.setdefault(canonical_url(full),(full,title,False))
                    external_count+=1
        except Exception as exc:
            errors.append('operator discovery: '+str(exc)[:140])
    try:
        while queue and len(visited)<spec.max_pages:
            url=queue.pop(0)
            if url in visited:continue
            visited.append(url)
            try:
                accept={'html':'text/html,application/xhtml+xml','json':'application/json','rss':'application/rss+xml,application/atom+xml,application/xml,text/xml'}.get(spec.kind,'*/*')
                raw,enc,actual=client.get(url,accept)
                links,next_links,page=list_links(raw,enc,spec,actual)
                listed=True
                if page:
                    structured=list(structured_links(getattr(page,'structured',[])))
                    structured_count+=len(structured)
                    links=links+structured
                    if spec.render_js and not external_count and not any(safe_link(actual,href,spec,True) for href,_ in links):
                        raw,enc,actual=render_html(actual,client)
                        links,next_links,page=list_links(raw,enc,spec,actual)
                        rendered+=1
                for href,title in links:
                    full=safe_link(actual,href,spec,True)
                    if not full:continue
                    recognized+=1
                    title=clean_title(str(title))
                    if relevant(title,spec):
                        key=canonical_url(full)
                        candidates.setdefault(key,(full,title,False))
                if page:
                    for nxt in pagination_links(spec,actual,links,next_links):
                        if nxt not in visited and nxt not in queue:queue.append(nxt)
            except Exception as exc:
                list_errors+=1;errors.append('listing: '+str(exc)[:140])
                if isinstance(exc,PolicyError):break
        limited=len(candidates)>spec.max_details or bool(queue) or len(prior)>spec.known_limit
        for key,(url,title,was_known) in list(candidates.items())[:spec.max_details]:
            try:
                raw,enc,actual=client.get(url)
                page=html_page(raw,enc)
                # Keep the old title for status matching; use a related detail heading for normal parsing.
                heads=[h.strip() for h in page.head if relevant(h,spec) and (normalize_title(title) in normalize_title(h) or normalize_title(h) in normalize_title(title))]
                parse_title=min(heads,key=len)[:220] if heads else title
                inspector=inspect_domestic if spec.broad else inspect_detail
                if name=='YBM 공식 공모전':
                    from .ybm_notice import inspect as inspector
                row,obs=inspector(page,parse_title,name,actual if name=='YBM 공식 공모전' else url,today)
                if spec.render_js and obs['state']=='unparsed':
                    raw,enc,actual=render_html(actual,client)
                    page=html_page(raw,enc)
                    row,obs=inspector(page,parse_title,name,actual if name=='YBM 공식 공모전' else url,today)
                    rendered+=1
                observations[key]=obs
                if row:
                    rows.append(row if name=='YBM 공식 공모전' else enrich_notice(row,page,url))
            except Exception as exc:
                observations[key]=failure(exc)
                errors.append('detail: '+str(exc)[:140])
        for key in set(prior)-set(observations):
            observations[key]={'state':'deferred','reason':'recheck limit or source time budget'}
        bad=sum(o['state'] in ('error','missing','blocked','deferred') for o in observations.values())
        unparsed=sum(o['state']=='unparsed' for o in observations.values())
        confirmed=sum(o['state'] in ('confirmed','cancelled','closed_explicit','restricted') for o in observations.values())
        if not listed and not confirmed:state='failed'
        elif bad or list_errors or unparsed or limited:state='partial'
        elif not recognized and not candidates and spec.kind=='html':state='layout_unknown'
        elif not candidates:state='no_matching'
        else:state='ok'
        ok=state in ('ok','no_matching','partial') and (listed or confirmed>0)
        summary=f'목록 {len(visited)}페이지 · 후보 {len(candidates)}건 · 기존 재조회 {known_count}건 · 확인 {confirmed}건 · 미해석 {unparsed}건 · 접근 실패/보류 {bad}건'
        if limited:summary+=' · 수집 한도 도달'
        if errors:summary+=' · '+errors[0]
        if state=='layout_unknown':summary+=' · 상세 링크 구조 미확인'
        return dict(name=name,ok=ok,count=len(rows),status=state,error=summary,observations=observations,confirmed=confirmed,pages=len(visited),candidates=len(candidates),known_checked=known_count,requests=getattr(client,'requests',0),retries=getattr(client,'retries',0),structured_links=structured_count,rendered_pages=rendered,operator_links=external_count,group=spec.group),rows
    except Exception as exc:
        return dict(name=name,ok=False,count=0,status='failed',error=str(exc)[:200],observations=observations),rows
