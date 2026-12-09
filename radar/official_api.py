"""Phase 12 bounded, read-only official API preflight.
No secret, raw body, URL query, exception text, or PII is printed or persisted.
Reference records and unverified notices must not enter the public catalog.
"""
import csv, datetime as dt, io, json, os, re, subprocess
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
import ssl, socket
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
MAX_BYTES=2_000_000
HOSTS={'apis.data.go.kr','openapi.q-net.or.kr','c.q-net.or.kr','www.chungnam.go.kr','www.bizinfo.go.kr'}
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
    with build_opener(NoRedirect()).open(req,timeout=15) as r:
        raw=r.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('oversized response')
    return raw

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

def kaggle():
    if not os.environ.get('KAGGLE_API_TOKEN'):return 'missing_secret',[]
    # Do not inherit other repository secrets into the external CLI process.
    env={k:v for k,v in os.environ.items() if k in ('PATH','HOME','LANG','LC_ALL','KAGGLE_API_TOKEN','SYSTEMROOT')}
    p=subprocess.run(['kaggle','competitions','list','--csv'],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45,check=False)
    if p.returncode:
        msg=(p.stderr+p.stdout).lower()
        if re.search(rb'401|unauthorized|invalid.{0,20}token|authentication required|invalid credentials',msg):return 'cli_auth_error',[]
        if re.search(rb'403|forbidden',msg):return 'cli_forbidden',[]
        if re.search(rb'certificate|ssl|tls',msg):return 'cli_tls_error',[]
        if re.search(rb'unrecognized arguments|invalid choice',msg):return 'cli_arguments_error',[]
        if re.search(rb'modulenotfound|importerror|attributeerror',msg):return 'cli_dependency_error',[]
        return 'cli_error',[]
    if len(p.stdout)>MAX_BYTES:return 'oversized',[]
    reader=csv.DictReader(io.StringIO(p.stdout.decode('utf-8-sig')))
    if not reader.fieldnames or 'ref' not in reader.fieldnames:return 'schema_review',[]
    rows=list(reader)
    return ('ok' if rows else 'empty'),rows

def probe(spec):
    if spec['role']=='spec_pending':return 'spec_pending',[]
    key=os.environ.get(spec['secret'],'') if spec['secret'] else ''
    if spec['secret'] and not key:return 'missing_secret',[]
    try:
        if spec['id']=='01':return kaggle()
        return decode(fetch(spec,key),spec['id'])
    except HTTPError as exc:return 'http_'+str(exc.code),[]
    except URLError as exc:
        reason=exc.reason
        if isinstance(reason,ssl.SSLError):return 'tls_error',[]
        if isinstance(reason,(TimeoutError,socket.timeout)):return 'timeout',[]
        if isinstance(reason,socket.gaierror):return 'dns_error',[]
        return 'network_error',[]
    except subprocess.TimeoutExpired:return 'timeout',[]
    except Exception as exc:return 'error_'+type(exc).__name__,[]

def report():
    registry=manifest();results=[];found=[];discovered=[]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as pool:
        for spec,(state,rows) in zip(registry['services'],pool.map(probe,registry['services'])):
            # Field names only, restricted to identifier syntax. Never dump payloads.
            fields=sorted({k for row in rows[:5] for k in row if isinstance(k,str) and re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]{0,70}',k)})
            secrets=[os.environ.get(n,'') for n in ('DATA_GO_KR_SERVICE_KEY','BIZINFO_API_KEY','KAGGLE_API_TOKEN')]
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
