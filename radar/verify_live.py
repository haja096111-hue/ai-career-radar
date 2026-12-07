"""Verify the publicly deployed artifact byte-for-byte against the build."""
import hashlib, os, time
from urllib.request import Request,urlopen
from urllib.parse import urljoin,urlsplit,urlencode
from pathlib import Path

FILES={'index.html':'INDEX_SHA','assets/radar.js':'JS_SHA','assets/radar.css':'CSS_SHA','data.json':'DATA_SHA','assets/career.js':'CAREER_SHA','assets/career-reviewed.js':'REVIEWED_SHA','assets/projects.js':'PROJECTS_SHA','assets/portfolio.js':'PORTFOLIO_SHA','assets/alerts.js':'ALERTS_SHA','alerts.json':'FEED_SHA','feed.xml':'RSS_SHA'}

def fingerprint(root='site'):
    return {env:hashlib.sha256((Path(root)/path).read_bytes()).hexdigest() for path,env in FILES.items()}

def verify(base,expected,run_id,attempts=8,delay=8,fetch=None):
    p=urlsplit(base)
    if p.scheme!='https' or not p.hostname or p.username or p.password:
        raise ValueError('Expected an HTTPS GitHub Pages URL')
    if not all(len(expected.get(key,''))==64 for key in FILES.values()):
        raise ValueError('Missing build fingerprint')
    base=base.rstrip('/')+'/'
    if fetch is None:
        def fetch(url):
            with urlopen(Request(url,headers={'Cache-Control':'no-cache','User-Agent':'AI-Career-Radar-Release-Check'}),timeout=12) as response:
                if urlsplit(response.geturl()).hostname!=p.hostname:raise ValueError('unexpected public redirect')
                return response.read(10000001)
    for attempt in range(attempts):
        failures=[]
        for path,key in FILES.items():
            url=urljoin(base,path)+'?'+urlencode({'radar_verify':run_id+'-'+str(attempt)})
            try:
                actual=hashlib.sha256(fetch(url)).hexdigest()
                if actual!=expected[key]:failures.append(path+' SHA-256 mismatch')
                else:print('Public artifact OK:',path,flush=True)
            except Exception as exc:failures.append(path+': '+str(exc)[:160])
        if not failures:
            print(f'Public deployment verification PASS: all {len(FILES)} artifacts match the build',flush=True)
            return
        print('Attempt',attempt+1,':','; '.join(failures),flush=True)
        if attempt+1<attempts:time.sleep(delay)
    raise RuntimeError('Public deployment verification failed: '+'; '.join(failures))
if __name__=='__main__':
    if os.environ.get('GITHUB_OUTPUT') and os.environ.get('RADAR_FINGERPRINT')=='1':
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as f:
            for k,v in fingerprint().items():f.write(k.lower()+'='+v+'\n')
    else:
        verify(os.environ['PAGE_URL'],{k:os.environ.get(k,'') for k in FILES.values()},os.environ.get('GITHUB_RUN_ID','manual'))
