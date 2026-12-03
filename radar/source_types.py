"""Source descriptors and transport formats, independent of individual sites."""
from dataclasses import dataclass
import json, re, xml.etree.ElementTree as ET
from urllib.parse import urljoin
from .parser import Page

@dataclass(frozen=True)
class Source:
    name:str
    url:str
    pattern:str
    kind:str='html'
    items_key:str='items'
    title_key:str='title'
    url_key:str='url'
    max_pages:int=3
    max_details:int=30
    known_limit:int=24
    render_js:bool=False
    broad:bool=False
    discovery_urls:tuple=()
    seed_links:tuple=()
    group:str='전문 플랫폼'
    global_kind:str=''
    def __iter__(self):return iter((self.name,self.url,self.pattern))

def descriptor(spec):
    return spec if isinstance(spec,Source) else Source(*spec)

def html_page(raw,encoding='utf-8'):
    p=Page();p.feed(raw.decode(encoding,'replace'));return p

def list_links(raw,encoding,spec,base):
    """JSON and RSS are discovery only; every candidate still requires a notice check."""
    if spec.kind=='html':
        p=html_page(raw,encoding)
        return p.links,getattr(p,'next_links',[]),p
    if spec.kind=='json':
        obj=json.loads(raw.decode(encoding))
        rows=obj if isinstance(obj,list) else obj.get(spec.items_key)
        if not isinstance(rows,list):raise ValueError('JSON items array missing')
        links=[(str(x.get(spec.url_key,'')),str(x.get(spec.title_key,''))) for x in rows if isinstance(x,dict)]
        return links,[],None
    if spec.kind=='rss':
        if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('unsafe XML')
        root=ET.fromstring(raw)
        links=[]
        for x in root.findall('.//item'):
            links.append((x.findtext('link') or '',x.findtext('title') or ''))
        for x in root.findall('.//{http://www.w3.org/2005/Atom}entry'):
            link=x.find('{http://www.w3.org/2005/Atom}link')
            links.append((link.get('href','') if link is not None else '',x.findtext('{http://www.w3.org/2005/Atom}title') or ''))
        if root.tag.rsplit('}',1)[-1] not in ('rss','feed','RDF'):raise ValueError('unexpected XML feed root')
        return links,[],None
    raise ValueError('unsupported source kind '+spec.kind)
