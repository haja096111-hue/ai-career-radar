import datetime as dt
import json
import unittest
from urllib.error import HTTPError
from radar.global_api import SPECS,probe,collect_report,public_report,safe_hint,validate_report,headers,verify_discoveries,source_status

ROW={'event':'AI Agent Hackathon','href':'https://ai-openbuild.devpost.com/','id':1}
ENV={'CLIST_USERNAME':'example-user','CLIST_API_KEY':'example-test-only-key'}
class GlobalApiTests(unittest.TestCase):
    def test_header_only(self):
        self.assertEqual(headers('CLIST',ENV)['Authorization'],'ApiKey example-user:example-test-only-key')
        self.assertNotIn('example-test-only-key',SPECS['CLIST'][0])
        self.assertIsNone(headers('CLIST',{}))
    def test_sample_and_dedup(self):
        r,h=probe('CLIST',ENV,lambda u,h:{'objects':[ROW,ROW]})
        self.assertEqual((r['rows'],r['hints'],r['state']),(2,1,'ok'))
        self.assertEqual(h[0]['source'],'Devpost AI')
    def test_unknown_urls_and_generic_coding_excluded(self):
        for url in ('http://ai-openbuild.devpost.com/','https://user@ai-openbuild.devpost.com/','https://evil.example/','https://ai-openbuild.devpost.com/?token=abc','https://ai-openbuild.devpost.com:8080/'):
            self.assertIsNone(safe_hint('CLIST',dict(ROW,href=url)))
        self.assertIsNone(safe_hint('CLIST',dict(ROW,event='Programming Contest')))
    def test_no_key_and_denial(self):
        calls=[]
        def deny(u,h):
            calls.append(u);raise HTTPError(u,401,'denied',None,None)
        self.assertEqual(probe('Brabble',{},deny)[0]['state'],'pending')
        self.assertFalse(calls)
        self.assertEqual(probe('Brabble',{},deny,True)[0]['state'],'auth_required')
        self.assertEqual(len(calls),1)
    def test_schema_and_empty_distinguished(self):
        self.assertEqual(probe('Hackalendar',{},lambda u,h:{'data':[]})[0]['state'],'empty')
        self.assertEqual(probe('Hackalendar',{},lambda u,h:{'error':'oops'})[0]['state'],'schema_error')
    def test_public_counts_only_and_cache(self):
        calls=[]
        def f(u,h):
            calls.append(u);return {'objects':[ROW]} if 'clist' in u else {'data':[]} if 'hackalendar' in u else {'events':[]} if 'gtm' in u else {'status':'OK','result':[]}
        now=dt.datetime(2026,12,10,tzinfo=dt.timezone.utc)
        r=collect_report(ENV,now=now,fetcher=f)
        p=public_report(r)
        self.assertNotIn('hints',p)
        self.assertNotIn('example-test-only-key',json.dumps(p))
        self.assertNotIn('ai-openbuild',json.dumps(p))
        self.assertEqual(len(calls),3)
        c=collect_report(ENV,old=p,now=now+dt.timedelta(hours=1),fetcher=f)
        self.assertTrue(c['cached']);self.assertEqual(len(calls),3);self.assertEqual(c['hints'],[])
    def test_verified_only_and_existing_url_skip(self):
        r=collect_report(ENV,fetcher=lambda u,h:{'objects':[ROW]} if 'clist' in u else {'data':[]} if 'hackalendar' in u else {'events':[]} if 'gtm' in u else {'status':'OK','result':[]})
        called=[]
        def forbidden(*a,**k):
            called.append(a);raise AssertionError('must not refetch known URL')
        self.assertEqual(verify_discoveries(r,'2026-12-10',[ROW['href']],forbidden),([],0))
        self.assertEqual(called,[])
        r['hints'][0]['url']='https://evil.example/'
        with self.assertRaises(ValueError):validate_report(r)

    def test_official_rules_positive_and_restricted(self):
        from test_global import OV,RULE,TITLE,URL
        from radar.schema import validate_dataset
        from test_collector import sample
        r=collect_report(ENV,fetcher=lambda u,h:{'objects':[{'event':TITLE,'href':URL}]} if 'clist' in u else {'data':[]} if 'hackalendar' in u else {'events':[]})
        class Fake:
            restricted=False
            def __init__(self,url,**kw):pass
            def get(self,url):
                html=RULE if url.endswith('/rules') else OV
                if self.restricted:html=html.replace('North Korea','South Korea')
                return html.encode(),'utf-8',url
        rows,n=verify_discoveries(r,'2026-12-03',client_factory=Fake)
        self.assertEqual(n,1)
        self.assertEqual(len(rows),1)
        self.assertIn('CLIST',rows[0]['source'])
        status={x['name']:x for x in source_status(public_report(r),rows)}
        self.assertEqual(status['CLIST (API 발견용)']['count'],1)
        self.assertEqual(status['Brabble (API 발견용)']['status'],'pending')
        self.assertEqual(status['Codeforces (API 발견용)']['status'],'reference_only')
        self.assertEqual(rows[0]['deadline_at'],'2026-12-08T07:00:00+09:00')
        d=sample();d['items']=rows;validate_dataset(d)
        Fake.restricted=True
        self.assertEqual(verify_discoveries(r,'2026-12-03',client_factory=Fake),([],1))
    def test_reference_only_not_polled(self):
        def fail(*args):raise AssertionError('must not call')
        self.assertEqual(probe('Codeforces',{},fail)[0]['state'],'reference_only')
