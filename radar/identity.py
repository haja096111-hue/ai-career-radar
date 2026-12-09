"""Stable contest identity, source aliases and conservative duplicate matching."""
import hashlib, re
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

def canonical_url(url):
    p=urlsplit(url)
    host=(p.hostname or '').lower()
    if host.startswith('www.'):host=host[4:]
    path=p.path.rstrip('/') or '/'
    if host=='gcontest.co.kr':path=path.replace('/front/m/comp/view/','/front/comp/view/')
    omit={'device','utm_source','utm_medium','utm_campaign','utm_content','utm_term','fbclid','gclid','ref','referrer'}
    if host=='wevity.com':omit|={'gp','s'}
    q=sorted((k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if k.lower() not in omit)
    # Scheme is not a distinguishing identity; preserve actual URL for navigation.
    return urlunsplit(('https',host,path,urlencode(q),''))
def normalize_title(title):
    title=re.sub(r'^\s*(?:\[[^\]]+\]\s*)+','',title)
    return re.sub(r'[\W_]+','',title.lower())
def dedup_key(x):
    title=x['title']; norm=normalize_title(title)
    if 'ai불씨' in norm:return 'ai-bulssi-2026'
    if '미래직업' in norm and '평생교육' in norm:return 'busan-career-video-2026'
    if ('vividreplay' in norm or '비비드replay' in norm) and 'ai영상' in norm:return 'vivid-replay-'+x['start'][:4]
    if re.fullmatch(r'(?:ybm)?(?:수능영어)?부스터ai영상공모전',norm) and x['start']=='2026-11-26' and x['deadline']=='2026-12-20':return 'ybm-booster-video-2026'
    if '제5회' in norm and 'kwater' in norm and 'ai경진대회' in norm:return 'kwater-5-'+x['deadline']
    if 'aladdinx' in norm and 'ai창업경진대회' in norm:return 'aladdinx-'+x['deadline']
    return norm+'|'+x['deadline']
def overlaps(a,b):
    return a['start']<=b['deadline'] and b['start']<=a['deadline']
def same_event(a,b):
    if not overlaps(a,b):return False
    urls=lambda x:{canonical_url(x['url']),*(canonical_url(s['url']) for s in x.get('source_urls',[]) if s.get('url'))}
    if urls(a)&urls(b):return True
    # Only a known event key or exact normalized name plus close dates is merged.
    ka,kb=dedup_key(a),dedup_key(b)
    if ka==kb:return True
    na,nb=normalize_title(a['title']),normalize_title(b['title'])
    if na==nb and len(na)>=10:
        from datetime import date
        return abs((date.fromisoformat(a['start'])-date.fromisoformat(b['start'])).days)<=7
    return False
def distinct_id(row,used):
    seed=canonical_url(row['url'])+'|'+row['start']+'|'+row['title']
    i=hashlib.sha256(seed.encode()).hexdigest()[:24]
    n=0
    while i in used:
        n+=1;i=hashlib.sha256((seed+'|'+str(n)).encode()).hexdigest()[:24]
    return i
