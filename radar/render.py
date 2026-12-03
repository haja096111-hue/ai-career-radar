"""Optional JS renderer for individually approved public sources.
All browser resource loads are fulfilled through the same bounded robots-aware client.
Never log in, solve challenges, or load third-party resources.
"""
from .network import origin,PolicyError

def render_html(url,client):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError('Optional Playwright renderer not installed') from exc
    if not client.policy().can_fetch('AI-Career-Radar',url):
        raise PolicyError('robots.txt restricts rendering')
    errors=[];requests=0
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        try:
            context=browser.new_context(service_workers='block',accept_downloads=False,user_agent='AI-Career-Radar')
            if hasattr(context,'route_web_socket'):
                context.route_web_socket('**/*',lambda ws:ws.close())
            def route_request(route):
                nonlocal requests
                request=route.request
                try:
                    if requests>=15 or request.method!='GET' or origin(request.url)!=origin(url) or request.resource_type not in ('document','script','xhr','fetch'):
                        route.abort();return
                    requests+=1
                    raw,enc,actual=client.get(request.url,'*/*',limit=2000000)
                    if actual!=request.url:raise PolicyError('render redirect requires explicit source URL')
                    mime={'document':'text/html','script':'application/javascript','xhr':'application/json','fetch':'application/json'}[request.resource_type]
                    route.fulfill(status=200,content_type=mime+'; charset='+enc,body=raw)
                except Exception as exc:
                    errors.append(str(exc)[:120]);route.abort()
            context.route('**/*',route_request)
            page=context.new_page()
            page.goto(url,wait_until='domcontentloaded',timeout=15000)
            page.wait_for_timeout(1000)
            content=page.content()
            if len(content.encode('utf-8'))>3000000:raise ValueError('rendered DOM too large')
            return content.encode('utf-8'),'utf-8',url
        finally:browser.close()
