import datetime as dt,json,ssl,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError,URLError
from urllib.request import Request
from radar.archive import reconcile
from radar.identity import canonical_url,same_event
from radar.adapter import collect,pagination_links
from radar.source_types import Source,list_links,html_page
from radar.network import Client,PolicyError,SafeRedirect,retryable
from radar.parser import inspect_detail
from radar.pipeline import main
from radar.schema import validate_dataset,atomic_write
from test_collector import sample

T='2026-12-03T18:00:00+09:00'
D=T[:10]
def row(**kw):
    return dict(sample()['items'][0],**kw)
def merge(prev=(),recovery=(),found=(),obs=None,day=D):
    return reconcile(prev,recovery,found,obs or {},T,day)
class ArchiveTests(unittest.TestCase):
    def test_partial_failure_keeps_records(self):
        a,b=row(),row(id='b',url='https://example.org/b',title='AI 해커톤')
        out,added,restored=merge([a,b],found=[b],obs={canonical_url(a['url']):{'state':'error'}})
        self.assertEqual({x['id'] for x in out},{'fixture','b'})
        first=next(x for x in out if x['id']=='fixture')
        self.assertEqual(first['last_seen'],a['last_seen'])
        self.assertEqual(first['freshness'],'unconfirmed')
        self.assertEqual(added,0)
    def test_backup_recovery_idempotent(self):
        a,b=row(),row(id='b',url='https://example.org/b',title='AI 해커톤')
        out,added,restored=merge([a],[a,b])
        self.assertEqual(restored,1);self.assertEqual(added,0)
        again,added,restored=merge(out,[a,b])
        self.assertEqual(len(again),2);self.assertEqual(restored,0)
        self.assertEqual(len(next(x for x in again if x['id']=='b')['history']),1)
    def test_no_list_entry_not_cancelled(self):
        x=merge([row()])[0][0]
        self.assertEqual(x['status'],'open')
        self.assertEqual(x['freshness'],'unconfirmed')
    def test_missing_url_not_cancellation(self):
        a=row()
        x=merge([a],obs={canonical_url(a['url']):{'state':'missing','http_status':404}})[0][0]
        self.assertEqual(x['status'],'open')
        self.assertEqual(x['source_urls'][0]['http_status'],404)
    def test_deadline_expiry_archived(self):
        a=dict(row(),status='open')
        x=merge([a],day='2026-12-21')[0][0]
        self.assertEqual(x['status'],'closed')
        self.assertTrue(any(e['type']=='status_changed' for e in x['history']))
    def test_upcoming_not_deleted(self):
        a=row(start='2026-12-10')
        self.assertEqual(merge([],found=[a])[0][0]['status'],'upcoming')
    def test_explicit_cancel_and_reopen(self):
        a=row()
        out=merge([a],obs={canonical_url(a['url']):{'state':'cancelled','reason':'공식 취소'}})[0]
        self.assertEqual(out[0]['status'],'cancelled')
        x=merge(out)[0][0];self.assertEqual(x['status'],'cancelled')
        x=merge([x],found=[a])[0][0];self.assertEqual(x['status'],'open')
        self.assertTrue(any(e['type']=='reopened' for e in x['history']))
    def test_extension_and_rename_preserve_identity(self):
        a=row();b=row(id='renamed',title='AI 그림 공모전 기간 연장',deadline='2026-12-30')
        out,added,_=merge([a],found=[b])
        self.assertEqual(len(out),1);self.assertEqual(added,0)
        x=out[0];self.assertEqual(x['id'],a['id']);self.assertIn('renamed',x['alias_ids'])
        self.assertEqual(x['deadline'],'2026-12-30')
        self.assertTrue(any(e.get('changes',{}).get('deadline',{}).get('to')=='2026-12-30' for e in x['history']))
    def test_conflicting_crosspost_dates_flagged(self):
        a=row(title='대한민국 AI 이미지 창작 대회')
        b=row(id='b',url='https://example.net/b',title=a['title'],deadline='2026-12-25')
        x=merge([a],found=[b])[0][0]
        self.assertEqual(x['deadline'],a['deadline']);self.assertEqual(x['freshness'],'conflict')
    def test_vivid_crosspost_and_alias(self):
        a=row(title='VIVID RE:PLAY 6개 IP로 만드는 AI영상 공모전')
        b=row(id='duplicate',url='https://example.net/b',title='VIVID RE: PLAY - 총상금 2천만원 AI 영상 창작 공모전')
        out=merge([a,b])[0]
        self.assertEqual(len(out),1);self.assertIn('duplicate',out[0]['alias_ids'])
        self.assertEqual(len(out[0]['source_urls']),2)
    def test_same_title_different_years(self):
        a=row();b=row(start='2027-12-01',deadline='2027-12-20')
        out=merge([a],found=[b])[0]
        self.assertEqual(len(out),2);self.assertEqual(len({x['id'] for x in out}),2)
    def test_canonical_url(self):
        self.assertEqual(canonical_url('https://gcontest.co.kr/front/m/comp/view/123?utm_source=x'),canonical_url('https://gcontest.co.kr/front/comp/view/123'))
        self.assertNotEqual(canonical_url('https://www.wevity.com/?c=find&ix=1'),canonical_url('https://www.wevity.com/?c=find&ix=2'))
    def test_real_backup_restoration(self):
        root=Path(__file__).resolve().parents[1]
        prev=json.loads((root/'site/data.json').read_text())['items']
        recovery=json.loads((root/'radar/recovery/phase01.json').read_text())['items']
        out,_,_=merge(prev,recovery)
        expected={x['id'] for x in prev+recovery}
        represented={a for x in out for a in [x['id'],*x['alias_ids']]}
        self.assertTrue(expected<=represented)
class ParserTests(unittest.TestCase):
    def page(self,text):return html_page(text.encode())
    def test_cancelled_matching_heading(self):
        p=self.page('<h1>AI 그림 공모전 취소 안내</h1>')
        self.assertEqual(inspect_detail(p,'AI 그림 공모전','test','https://example.org',D)[1]['state'],'cancelled')
    def test_other_contest_cancellation_not_ours(self):
        p=self.page('<h1>AI 그림 공모전</h1><h3>AI 음악 공모전 취소 안내</h3><p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 대한민국 국민 누구나</p>')
        self.assertEqual(inspect_detail(p,'AI 그림 공모전','test','https://example.org',D)[1]['state'],'confirmed')
    def test_upcoming_and_past_parse(self):
        p=self.page('<h1>AI 그림 공모전</h1><p>접수기간 2026.12.10 ~ 12.20</p><p>참가자격: 대한민국 국민 누구나</p>')
        for day in ['2026-12-01','2026-12-25']:
            self.assertIsNotNone(inspect_detail(p,'AI 그림 공모전','test','https://example.org',day)[0])
    def test_explicit_restriction(self):
        p=self.page('<h1>AI 그림 공모전</h1><p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 대학생만</p>')
        self.assertEqual(inspect_detail(p,'AI 그림 공모전','test','https://example.org',D)[1]['state'],'restricted')
class AdapterTests(unittest.TestCase):
    def test_recheck_and_pagination(self):
        source=Source('fixture','https://example.org/list',r'^/contest/\d+$')
        pages={'https://example.org/list':'<a href="/contest/1">AI 그림 공모전</a><a rel="next" href="/list?page=2">다음</a>','https://example.org/list?page=2':'<a href="/contest/2">AI 영상 공모전</a>','https://example.org/contest/1':'<h1>AI 그림 공모전</h1><p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 누구나</p>','https://example.org/contest/2':'<h1>AI 영상 공모전</h1><p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 누구나</p>','https://example.org/contest/3':'<h1>AI 개발 공모전</h1><p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 누구나</p>'}
        class Fake:
            def __init__(self,url):pass
            def get(self,url,*args):return pages[url].encode(),'utf-8',url
        result,rows=collect(source,D,[{'url':'https://example.org/contest/3','title':'AI 개발 공모전'}],Fake)
        self.assertEqual(result['pages'],2);self.assertEqual(result['known_checked'],1)
        self.assertEqual(len(rows),3);self.assertEqual(result['status'],'ok')
    def test_zero_vs_unknown_layout(self):
        source=Source('fixture','https://example.org/list',r'^/contest/\d+$')
        class Fake:
            def __init__(self,url):pass
            def get(self,url,*args):return b'<a href="/contest/1">Other</a>','utf-8',url
        self.assertEqual(collect(source,D,client_factory=Fake)[0]['status'],'no_matching')
        class Unknown(Fake):
            def get(self,url,*args):return b'<div id="app"></div>','utf-8',url
        self.assertEqual(collect(source,D,client_factory=Unknown)[0]['status'],'layout_unknown')
    def test_structured_discovery(self):
        source=Source('fixture','https://example.org/list',r'^/contest/\d+$')
        pages={'https://example.org/list':'<script type="application/ld+json">{"@type":"ItemList","itemListElement":[{"@type":"ListItem","item":{"@type":"Event","name":"AI 그림 공모전","url":"/contest/1"}}]}</script>','https://example.org/contest/1':'<h1>AI 그림 공모전</h1><p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 누구나</p>'}
        class Fake:
            def __init__(self,url):pass
            def get(self,url,*args):return pages[url].encode(),'utf-8',url
        r,rows=collect(source,D,client_factory=Fake)
        self.assertEqual(r['structured_links'],1);self.assertEqual(len(rows),1)
    def test_json_and_rss_discovery(self):
        for kind,raw in [('json',b'{"items":[{"title":"AI Challenge","url":"/contest/1"}]}'),('rss',b'<rss><channel><item><title>AI Challenge</title><link>/contest/1</link></item></channel></rss>')]:
            source=Source('fixture','https://example.org/feed',r'^/contest/\d+$',kind=kind)
            self.assertEqual(list_links(raw,'utf-8',source,source.url)[0],[('/contest/1','AI Challenge')])
    def test_unsafe_xml(self):
        source=Source('fixture','https://example.org/feed','x',kind='rss')
        with self.assertRaises(ValueError):list_links(b'<!DOCTYPE foo [<!ENTITY x "hi">]><rss/>','utf-8',source,source.url)
    def test_pagination_does_not_follow_foreign_or_detail_links(self):
        s=Source('fixture','https://example.org/list',r'^/contest/\d+$')
        self.assertEqual(pagination_links(s,s.url,[],['https://other.org/list?page=2','/contest/3','/list?page=2']),['https://example.org/list?page=2'])
class NetworkTests(unittest.TestCase):
    def test_retry_rules(self):
        self.assertTrue(retryable(HTTPError('https://example.org',503,'busy',{},None)))
        self.assertFalse(retryable(HTTPError('https://example.org',403,'blocked',{},None)))
        self.assertFalse(retryable(URLError(ssl.SSLCertVerificationError('bad certificate'))))
    def test_reject_cross_origin_redirect(self):
        with self.assertRaises(PolicyError):SafeRedirect().redirect_request(Request('https://example.org/a'),None,302,'',{},'https://other.org/a')
    def test_robots_block(self):
        client=Client('https://example.org')
        from urllib.robotparser import RobotFileParser
        rp=RobotFileParser();rp.parse(['User-agent: *','Disallow: /private']);client.rp=rp
        with self.assertRaises(PolicyError):client.get('https://example.org/private')
    def test_real_retry_mock(self):
        from email.message import Message
        class Resp:
            headers=Message()
            def __enter__(self):return self
            def __exit__(self,*a):pass
            def geturl(self):return 'https://example.org/a'
            def read(self,n):return b'ok'
        class Opener:
            def __init__(self):self.n=0
            def open(self,req,timeout):
                self.n+=1
                if self.n==1:raise HTTPError(req.full_url,503,'busy',{},None)
                return Resp()
        with patch('radar.network.time.sleep'):
            c=Client('https://example.org',opener=Opener())
            self.assertEqual(c._read('https://example.org/a',20,'*/*')[0],b'ok')
            self.assertEqual(c.retries,1)
class FinalHardeningTests(unittest.TestCase):
    def test_related_status_not_our_cancellation(self):
        p=html_page('<h1>AI 그림 공모전</h1><p>접수기간 2026.12.01 ~ 12.20</p><p>참가자격: 누구나</p><h2>관련 공모전</h2><p>접수 상태: 취소</p>'.encode())
        self.assertEqual(inspect_detail(p,'AI 그림 공모전','test','https://example.org',D)[1]['state'],'confirmed')
    def test_matching_split_status_label(self):
        p=html_page('<h1>AI 그림 공모전</h1><p>접수 상태</p><p>취소</p>'.encode())
        self.assertEqual(inspect_detail(p,'AI 그림 공모전','test','https://example.org',D)[1]['state'],'cancelled')
    def test_partial_zero_does_not_claim_success(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'data.json';old=sample();atomic_write(path,old)
            partial={'name':'test','ok':True,'count':0,'confirmed':0,'status':'partial','error':'detail inaccessible'}
            fixed=dt.datetime.fromisoformat(T)
            with patch('radar.pipeline.SOURCES',[('test','https://example.org','x')]),patch('radar.pipeline.collect',return_value=(partial,[])),patch('radar.pipeline.now',return_value=fixed):
                main(path)
            self.assertEqual(json.loads(path.read_text())['last_success'],old['last_success'])
    def test_crawl_delay_is_respected(self):
        c=Client('https://example.org')
        with patch.object(c,'_read',return_value=(b'User-agent: *\nCrawl-delay: 5\nRequest-rate: 1/10\n','utf-8','https://example.org/robots.txt')):
            c.policy()
        self.assertEqual(c.pacing,10)
    def test_conflict_resolved_by_primary_update(self):
        a=row(title='대한민국 AI 이미지 창작 대회')
        secondary=row(id='alternate',title=a['title'],url='https://example.net/b',deadline='2026-12-25')
        primary=row(title=a['title'],deadline='2026-12-25')
        x=merge([a],found=[secondary,primary])[0][0]
        self.assertEqual(x['deadline'],'2026-12-25')
        self.assertEqual(x['freshness'],'confirmed')
if __name__=='__main__':unittest.main()
