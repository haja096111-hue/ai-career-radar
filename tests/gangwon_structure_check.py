"""Read-only Gangwon listing structure diagnostics; do not execute JS."""
from html.parser import HTMLParser
from radar.network import Client
import re
URL='https://state.gwd.go.kr/portal/bulletin/notification?articleSeq=0&pageIndex=1&searchCondition=&searchKeyword='
class Inspect(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.matches=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag not in ('a','button','tr','td','form','input'):return
        vals={k:v for k,v in d.items() if k in ('href','onclick','action','name','id','data-articleseq','data-article-seq') and v and re.search(r'article|view|detail|board|goPage|fn_|javascript',v,re.I)}
        if vals and len(self.matches)<35:
            self.matches.append((tag,{k:v[:200] for k,v in vals.items()}))
for url in (URL,'https://state.gwd.go.kr/portal/bulletin/notification'):
    try:
        raw,enc,actual=Client(url,budget=25,attempts=1).get(url)
        p=Inspect();p.feed(raw.decode(enc,'replace'))
        print('Gangwon',actual,'bytes',len(raw),'structure',p.matches,flush=True)
    except Exception as exc: print('Gangwon diagnostic',type(exc).__name__,str(exc)[:160],flush=True)
