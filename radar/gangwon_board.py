"""Extract only the observed Gangwon numeric goPage anchor format; never execute JS."""
from html.parser import HTMLParser
import re

class BoardLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.current=None
        self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag!='a':return
        self.current=None
        d=dict(attrs)
        m=re.fullmatch(r'\s*goPage\(([1-9]\d{0,11})\);\s*return false;\s*',d.get('onclick') or '')
        if m:self.current=(m[1],[])
    def handle_data(self,data):
        if self.current:self.current[1].append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.current:
            key,parts=self.current
            title=' '.join(' '.join(parts).split())
            if title:self.links.append(('/portal/bulletin/notification?articleSeq='+key,title))
            self.current=None

def gangwon_links(raw,encoding):
    p=BoardLinks()
    p.feed(raw.decode(encoding,'replace'))
    return p.links
