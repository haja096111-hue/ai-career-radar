"""Phase 12 bounded, read-only official API preflight.
No secret, raw body, URL query, exception text, or PII is printed or persisted.
Reference records and unverified notices must not enter the public catalog.
"""
import datetime as dt, json, os, re
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
import ssl, socket
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
MAX_BYTES=2_000_000
HOSTS={'apis.data.go.kr','openapi.q-net.or.kr','c.q-net.or.kr','www.chungnam.go.kr','www.bizinfo.go.kr','www.youthcenter.go.kr'}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def manifest():
    return json.loads((ROOT/'radar/official_api_registry.json').read_text(encoding='utf-8'))

def endpoint(url):
    p=urlsplit(url)
    if p.scheme!='https' or p.hostname not in HOSTS or p.username or p.password or p.port not in (None,443) or p.query or p.fragment:
        raise ValueError('unsafe endpoint')
    return url

def fetch(spec,key):
    params={k:(str(dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).year) if v=='CURRENT_YEAR' else v) for k,v in spec['params'].items()}
    if spec['param']:params[spec['param']]=key
    url=endpoint(spec['url'])+'?'+urlencode(params)
    req=Request(url,headers={'Accept':'application/json, application/xml, text/xml','User-Agent':'AI-Career-Radar'})
    # Only the four legacy Q-Net endpoints exhibited persistent timeouts.
    # Retry their read-only HTTPS requests once; never downgrade TLS or retry auth errors.
    timeouts=(15,25) if spec['id'] in ('03','13','14','15') and urlsplit(spec['url']).hostname=='openapi.q-net.or.kr' else (15,)
    for index,timeout in enumerate(timeouts):
        try:
            with build_opener(NoRedirect()).open(req,timeout=timeout) as r:
                raw=r.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES:raise ValueError('oversized response')
            return raw
        except (TimeoutError,URLError) as exc:
            timed_out=isinstance(exc,TimeoutError) or (isinstance(exc,URLError) and isinstance(exc.reason,(TimeoutError,socket.timeout)))
            if not timed_out or index+1==len(timeouts):raise


def decode(raw,source):
    """Accept only explicit structured response containers; error codes beat row count."""
    raw=raw.strip()
    if raw.startswith(b'\xef\xbb\xbf'):raw=raw[3:]
    if raw.startswith((b'{',b'[')):
        obj=json.loads(raw)
    elif raw.startswith(b'<'):
        if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('unsafe XML')
        root=ET.fromstring(raw)
        def convert(node):
            if not len(node):return node.text or ''
            out={}
            for c in node:
                tag=c.tag.rsplit('}',1)[-1];v=convert(c)
                if tag in out:
                    if not isinstance(out[tag],list):out[tag]=[out[tag]]
                    out[tag].append(v)
                else:out[tag]=v
            return out
        if root.tag.rsplit('}',1)[-1].lower()=='html':raise ValueError('HTML response')
        obj={root.tag.rsplit('}',1)[-1]:convert(root)}
    else:raise ValueError('unrecognized response')
    errors=[]; groups=[]; recognized=False
    def walk(v,depth=0):
        nonlocal recognized
        if depth>10:return
        if isinstance(v,dict):
            for k,x in v.items():
                if k.lower() in ('resultcode','returnreasoncode','errorcode'):
                    val=str(x)
                    success={'00','0','0000','SUCCESS'}|({'09'} if source in ('06','07') else set())
                    if val not in success:errors.append(val if re.fullmatch(r'[0-9]{1,5}',val) else 'provider_error')
                if k.lower() in ('items','item','data','list','rows','resultlist','body','response','channel'):
                    recognized=True
                    if isinstance(x,list) and all(isinstance(y,dict) for y in x):groups.append(x)
                    elif k.lower()=='item' and isinstance(x,dict):groups.append([x])
                    elif k.lower() in ('items','data','list','rows','resultlist') and isinstance(x,dict) and all(not isinstance(y,(dict,list)) for y in x.values()):groups.append([x])
                walk(x,depth+1)
        elif isinstance(v,list):
            for x in v:walk(x,depth+1)
    if isinstance(obj,list) and all(isinstance(x,dict) for x in obj):groups.append(obj);recognized=True
    walk(obj)
    if errors:return 'provider_error_'+errors[0],[]
    if not recognized:raise ValueError('response structure unknown')
    rows=max(groups,key=len,default=[])
    if rows and all(set(r)=={'item'} and isinstance(r['item'],dict) for r in rows):rows=[r['item'] for r in rows]
    if not rows and not isinstance(obj,list):
        # An empty container is not proof of authentication unless an explicit normal code or data array exists.
        if not re.search(rb'"data"\s*:\s*\[\s*\]|"items"\s*:\s*\[\s*\]|<resultCode>0{1,4}</resultCode>|"resultCode"\s*:\s*"?0{1,4}"?',raw):return 'schema_review',[]
    return ('ok' if rows else 'empty'),rows

KAGGLE_LIST='https://api.kaggle.com/v1/competitions.CompetitionApiService/ListCompetitions'
def kaggle():
    token=os.environ.get('KAGGLE_API_TOKEN','').strip()
    if not token:return 'missing_secret',[]
    # Official SDK uses this read-only POST endpoint and BearerAuth.
    # No subprocess, dependency drift, credential in URL, or redirect.
    req=Request(KAGGLE_LIST,data=b'{"pageSize":20}',method='POST',
        headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','Accept':'application/json','User-Agent':'AI-Career-Radar'})
    with build_opener(NoRedirect()).open(req,timeout=20) as response:
        raw=response.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:return 'oversized',[]
    obj=json.loads(raw)
    if not isinstance(obj,dict):return 'schema_review',[]
    if isinstance(obj.get('code'),int) and obj['code']>=400:return 'http_'+str(obj['code']),[]
    rows=obj.get('competitions')
    if not isinstance(rows,list) or not all(isinstance(x,dict) and isinstance(x.get('ref'),str) and isinstance(x.get('title'),str) for x in rows):return 'schema_review',[]
    return ('ok' if rows else 'empty'),rows[:20]

def youth_rows(raw):
    obj=json.loads(raw)
    if not isinstance(obj,dict):return 'schema_review',[]
    code=str(obj.get('resultCode',''))
    if code not in ('200','0','00','0000','SUCCESS'):
        return 'provider_error_'+(code if re.fullmatch(r'[0-9]{1,5}',code) else 'unknown'),[]
    result=obj.get('result')
    rows=result.get('youthPolicyList') if isinstance(result,dict) else None
    if not isinstance(rows,list) or not all(isinstance(x,dict) and isinstance(x.get('plcyNo'),str) and isinstance(x.get('plcyNm'),str) for x in rows):return 'schema_review',[]
    return ('ok' if rows else 'empty'),rows

YOUTH_QUERIES=('AI','자격증','취업','창업','교육','재직자','직무','응시료','훈련','일학습')
def youth(spec,key):
    # 15 bounded calls, no unbounded pagination. Interleave lists so the first
    # keyword cannot consume the entire review budget. Failure preserves prior.
    batches=[]
    for page,keywords in ((1,YOUTH_QUERIES),(2,YOUTH_QUERIES[:5])):
        for keyword in keywords:
            query=dict(spec,params=dict(spec['params'],plcyNm=keyword,pageNum=page))
            state,rows=youth_rows(fetch(query,key))
            if state not in ('ok','empty'):return state,[]
            batches.append(rows[:20])
    unique={}
    for i in range(20):
        for batch in batches:
            if i<len(batch):unique.setdefault(batch[i]['plcyNo'],batch[i])
    return ('ok' if unique else 'empty'),list(unique.values())

def probe_once(spec):
    if spec['role']=='spec_pending':return 'spec_pending',[]
    key=os.environ.get(spec['secret'],'') if spec['secret'] else ''
    if spec['secret'] and not key:return 'missing_secret',[]
    try:
        if spec['id']=='01':return kaggle()
        if spec['id']=='04':return youth(spec,key)
        return decode(fetch(spec,key),spec['id'])
    except HTTPError as exc:return 'http_'+str(exc.code),[]
    except (TimeoutError,socket.timeout):return 'timeout',[]
    except URLError as exc:
        reason=exc.reason
        if isinstance(reason,ssl.SSLError):return 'tls_error',[]
        if isinstance(reason,(TimeoutError,socket.timeout)):return 'timeout',[]
        if isinstance(reason,socket.gaierror):return 'dns_error',[]
        return 'network_error',[]
    except Exception as exc:return 'error_'+type(exc).__name__,[]

def probe(spec):
    state,rows=probe_once(spec)
    # Retry transient timeouts once only for the affected Q-Net sources.
    if state=='timeout' and spec['id'] in ('03','13','14','15'):
        state,rows=probe_once(spec)
    return state,rows

def report():
    registry=manifest();results=[];found=[];discovered=[]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as pool:
        for spec,(state,rows) in zip(registry['services'],pool.map(probe,registry['services'])):
            # Field names only, restricted to identifier syntax. Never dump payloads.
            fields=sorted({k for row in rows[:5] for k in row if isinstance(k,str) and re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]{0,70}',k)})
            secrets=[os.environ.get(n,'') for n in ('DATA_GO_KR_SERVICE_KEY','BIZINFO_API_KEY','KAGGLE_API_TOKEN','YOUTH_POLICY_API_KEY')]
            fields=[f for f in fields if not any(s and s in f for s in secrets)]
            from .official_collect import map_rows
            from .official_runtime import candidates
            discovered.extend(candidates(spec,rows) if state=='ok' else [])
            accepted,review=map_rows(spec,rows,dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()) if state=='ok' else ([],0)
            found.extend(accepted)
            result={'id':spec['id'],'name':spec['name'],'role':spec['role'],'state':state,'rows':len(rows),'fields':fields,'accepted':len(accepted),'review':review}
            results.append(result)
            print(spec['id'],state,'rows',len(rows),flush=True)
    from .official_collect import dryrun
    audit=dryrun(found)
    print('API catalog dry-run:',json.dumps(audit),flush=True)
    out={'candidates':discovered,'catalog_audit':audit,'checked_at':dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds'),'results':results,'pending':registry['pending']}
    (ROOT/'official-api-preflight.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('API candidate links:',len(discovered),flush=True)
    print('API preflight summary:',json.dumps({s:sum(r['state']==s for r in results) for s in sorted({r['state'] for r in results})}))
    return out

if __name__=='__main__':report()
