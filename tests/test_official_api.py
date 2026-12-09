import unittest
from unittest.mock import patch
from radar.official_api import manifest,endpoint,decode,probe
class OfficialAPITests(unittest.TestCase):
    def test_registry(self):
        r=manifest();self.assertEqual(len(r['services']),19);self.assertEqual({x['id'] for x in r['pending']},{'04','05'})
        self.assertEqual(len({x['id'] for x in r['services']}),19)
        for s in r['services']:
            if s['id']!='01':endpoint(s['url'])
    def test_error_overrides_rows(self):
        self.assertEqual(decode(b'{"response":{"header":{"resultCode":"30"},"body":{"items":[{"title":"x"}]}}}','02'),('provider_error_30',[]))
    def test_json_xml(self):
        self.assertEqual(decode(b'{"data":[{"title":"x"}]}','02'),('ok',[{'title':'x'}]))
        self.assertEqual(decode(b'<response><header><resultCode>00</resultCode></header><body><items><item><title>x</title></item></items></body></response>','03'),('ok',[{'title':'x'}]))
    def test_empty_and_unknown(self):
        self.assertEqual(decode(b'{"data":[]}','02'),('empty',[]))
        with self.assertRaises(ValueError):decode(b'<html>Access denied</html>','02')
        with self.assertRaises(ValueError):decode(b'<!DOCTYPE x><x/>','02')
    def test_transport_safety(self):
        for url in ['http://apis.data.go.kr/a','https://evil.example/a','https://apis.data.go.kr/a?serviceKey=x','https://user@apis.data.go.kr/a']:
            with self.assertRaises(ValueError):endpoint(url)
    def test_missing_key_no_request(self):
        with patch.dict('os.environ',{},clear=True),patch('radar.official_api.fetch') as fetch:
            self.assertEqual(probe(manifest()['services'][1]),('missing_secret',[]));fetch.assert_not_called()
    def test_pending_no_request(self):
        s=next(s for s in manifest()['services'] if s['id']=='19')
        with patch('radar.official_api.fetch') as fetch:
            self.assertEqual(probe(s),('spec_pending',[]));fetch.assert_not_called()
