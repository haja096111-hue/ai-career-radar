"""Bounded, policy-aware network access. No SSL bypass or authentication bypass."""
import socket, ssl, time
from urllib import request, robotparser
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urljoin
from .config import UA

class PolicyError(Exception):pass
class BudgetError(Exception):pass

def origin(url):
    p=urlsplit(url)
    if p.scheme not in ('http','https') or not p.hostname or p.username or p.password:
        raise PolicyError('invalid HTTP URL')
    return (p.scheme,p.hostname.lower(),p.port or (443 if p.scheme=='https' else 80))
class SafeRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        target=urljoin(req.full_url,newurl)
        if origin(target)!=origin(req.full_url):
            raise PolicyError('cross-origin redirect not permitted; configure verified destination explicitly')
        policy=getattr(self,'policy',None)
        if policy is not None and not policy.can_fetch(UA,target):raise PolicyError('robots.txt restricts redirect target')
        return super().redirect_request(req,fp,code,msg,headers,target)

def retryable(exc):
    if isinstance(exc,HTTPError):return exc.code in (408,429,500,502,503,504)
    if isinstance(exc,URLError):
        return not isinstance(exc.reason,(ssl.SSLError,ssl.CertificateError))
    return isinstance(exc,(TimeoutError,socket.timeout,ConnectionError))
def failure(exc):
    if isinstance(exc,HTTPError):
        return {'state':'missing' if exc.code in (404,410) else 'blocked' if exc.code in (401,403,429) else 'error','http_status':exc.code,'reason':str(exc)[:180]}
    if isinstance(exc,PolicyError):return {'state':'blocked','reason':str(exc)[:180]}
    if isinstance(exc,BudgetError):return {'state':'deferred','reason':str(exc)[:180]}
    return {'state':'error','reason':str(exc)[:180]}

class Client:
    def __init__(self,base,budget=75,attempts=2,opener=None):
        self.base=origin(base)
        self.deadline=time.monotonic()+budget
        self.attempts=attempts
        self.redirect=SafeRedirect()
        self.opener=opener or request.build_opener(self.redirect)
        self.rp=None
        self.requests=0
        self.retries=0
        self.last_request=0
        self.pacing=.5
    def _remaining(self):
        left=self.deadline-time.monotonic()
        if left<.5:raise BudgetError('source time budget exceeded')
        return left
    def _read(self,url,limit,accept):
        if origin(url)!=self.base:raise PolicyError('URL outside configured origin')
        for attempt in range(self.attempts):
            left=self._remaining()
            delay=max(0,self.pacing-(time.monotonic()-self.last_request))
            if delay:
                if delay>=left-.5:raise BudgetError('robots crawl delay exceeds source time budget')
                time.sleep(delay)
            try:
                self.requests+=1;self.last_request=time.monotonic()
                req=request.Request(url,headers={'User-Agent':UA,'Accept':accept})
                with self.opener.open(req,timeout=min(10,self._remaining())) as response:
                    if origin(response.geturl())!=self.base:raise PolicyError('unexpected redirect')
                    raw=response.read(limit+1)
                    if len(raw)>limit:raise ValueError('response exceeds size limit')
                    return raw,response.headers.get_content_charset() or 'utf-8',response.geturl()
            except Exception as exc:
                if attempt+1>=self.attempts or not retryable(exc):raise
                # Do not retry authentication/robots denial or invalid certificates.
                self.retries+=1
                wait=1+attempt
                if isinstance(exc,HTTPError) and exc.headers:
                    retry_after=exc.headers.get('Retry-After','')
                    if retry_after.isdigit():wait=max(wait,int(retry_after))
                if wait>=self._remaining():raise BudgetError('retry exceeds source time budget') from exc
                time.sleep(wait)
    def policy(self):
        if self.rp is not None:return self.rp
        scheme,host,port=self.base
        root=f'{scheme}://{host}'+(':'+str(port) if port not in (80,443) else '')
        rp=robotparser.RobotFileParser(root+'/robots.txt')
        try:
            raw,enc,_=self._read(root+'/robots.txt',512000,'text/plain,*/*')
            # Error/login HTML is not a robots policy.
            if raw.lstrip().startswith(b'<'):raise PolicyError('robots.txt returned HTML')
            rp.parse(raw.decode(enc,'replace').splitlines())
        except HTTPError as exc:
            if exc.code==404:rp.parse([])
            else:raise PolicyError('robots.txt unavailable: '+str(exc)) from exc
        self.rp=rp
        delay=rp.crawl_delay(UA)
        rate=rp.request_rate(UA)
        self.pacing=max(.5,float(delay or 0),rate.seconds/rate.requests if rate and rate.requests else 0)
        self.redirect.policy=rp
        return rp
    def get(self,url,accept='text/html,application/xhtml+xml',limit=3000000):
        if origin(url)!=self.base:raise PolicyError('URL outside configured origin')
        if not self.policy().can_fetch(UA,url):raise PolicyError('robots.txt restricts access')
        return self._read(url,limit,accept)
