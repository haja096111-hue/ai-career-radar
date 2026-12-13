"""Credential-free transport diagnostics. No plain HTTP request or TLS downgrade."""
import socket, ssl
from urllib.request import Request, build_opener
from urllib.error import HTTPError
from radar.official_api import NoRedirect

def check(host,path):
    try:
        socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
        print(host,'DNS OK',flush=True)
    except OSError as e:
        print(host,'DNS',type(e).__name__,flush=True);return
    try:
        with socket.create_connection((host,443),timeout=8) as s:
            print(host,'TCP443 OK',flush=True)
            with ssl.create_default_context().wrap_socket(s,server_hostname=host) as tls:
                print(host,'TLS',tls.version(),flush=True)
    except OSError as e:
        print(host,'TCP/TLS',type(e).__name__,flush=True);return
    try:
        with build_opener(NoRedirect()).open(Request('https://'+host+path,headers={'User-Agent':'AI-Career-Radar'}),timeout=8) as r:
            print(host,'HTTP',r.status,flush=True)
    except HTTPError as e:print(host,'HTTP',e.code,flush=True)
    except OSError as e:print(host,'HTTP',type(e).__name__,flush=True)
check('openapi.q-net.or.kr','/api/service/rest/InquiryTestInformationNTQSVC/getJMList')
check('c.q-net.or.kr','/openapi/ExamStd/cosejmlist.do')
