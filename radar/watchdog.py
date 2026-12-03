"""Independent public health check; no personal data or credentials."""
import datetime as dt,json
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
BASE='https://haja096111-hue.github.io/ai-career-radar/'
def assess(data,feed,now):
    h=feed['health'];issues=[]
    for label,value in [('catalog',data.get('updated')),('feed',feed.get('updated')),('last successful collection',data.get('last_success'))]:
        try:
            age=now-dt.datetime.fromisoformat(value)
            if age>dt.timedelta(hours=48) or age<dt.timedelta(minutes=-10):issues.append(label+' timestamp outside expected range')
        except (ValueError,TypeError):issues.append(label+' timestamp missing or invalid')
    if data.get('updated')!=feed.get('updated'):issues.append('catalog/feed timestamp mismatch')
    if h.get('configured',0)>0 and h.get('accessible',0)==0:issues.append('all sources inaccessible')
    return issues
def fetch(path):
    with urlopen(Request(BASE+path+'?health=1',headers={'Cache-Control':'no-cache','User-Agent':'AI-Career-Radar-Health'}),timeout=20) as r:
        if urlsplit(r.geturl()).hostname!=urlsplit(BASE).hostname:raise ValueError('unexpected redirect')
        return json.loads(r.read(10000001))
if __name__=='__main__':
    data,feed=fetch('data.json'),fetch('alerts.json')
    problems=assess(data,feed,dt.datetime.now(dt.timezone.utc))
    if problems:raise SystemExit('Public health FAIL: '+'; '.join(problems))
    print('Public health PASS: catalog and feed current; accessible sources present')
    if not feed['health'].get('extracted'):print('::warning::No source extracted notices in latest run')
