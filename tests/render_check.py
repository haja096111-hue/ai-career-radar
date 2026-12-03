"""Real Chromium check of dynamic public DOM via a local HTTP fixture."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from radar.network import Client
from radar.render import render_html
from radar.source_types import html_page
class Handler(BaseHTTPRequestHandler):
    hits=[]
    def do_GET(self):
        self.hits.append(self.path)
        data={'/robots.txt':('text/plain','User-agent: *\nDisallow: /private\n'),'/list':('text/html','<!doctype html><div id="app"></div><script src="/app.js"></script>'),'/app.js':('application/javascript','document.getElementById("app").innerHTML="<a href=/contest/1>AI 그림 공모전</a>";fetch("/private").catch(()=>{});'),'/private':('text/plain','must not load')}
        if self.path not in data:self.send_error(404);return
        mime,body=data[self.path]
        raw=body.encode('utf-8');self.send_response(200);self.send_header('Content-Type',mime+'; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
thread=Thread(target=server.serve_forever,daemon=True);thread.start()
try:
    url=f'http://127.0.0.1:{server.server_port}/list'
    raw,enc,_=render_html(url,Client(url))
    p=html_page(raw,enc)
    assert ('/contest/1','AI 그림 공모전') in p.links,p.links
    assert '/app.js' in Handler.hits
    assert '/private' not in Handler.hits
    print('Dynamic browser fixture PASS: JS-created link parsed; robots-blocked resource never requested')
finally:server.shutdown();server.server_close()
