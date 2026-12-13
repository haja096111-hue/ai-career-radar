import unittest
from unittest.mock import patch
from urllib.error import URLError, HTTPError
from radar.official_api import fetch,probe,manifest

def spec(id):
    return next(x for x in manifest()['services'] if x['id']==id)

class QnetTransportTests(unittest.TestCase):
    def test_retry_once_only_for_legacy_qnet(self):
        with patch('radar.official_api.build_opener') as opener:
            o=opener.return_value.open
            response=o.return_value
            response.__enter__.return_value.read.return_value=b'{"data":[]}'
            o.side_effect=[URLError(TimeoutError()),response]
            self.assertEqual(fetch(spec('03'),'fake-key'),b'{"data":[]}')
            self.assertEqual([x.kwargs['timeout'] for x in o.call_args_list],[15,25])
            self.assertTrue(all(x.args[0].full_url.startswith('https://openapi.q-net.or.kr/') for x in o.call_args_list))
    def test_normal_api_not_retried(self):
        with patch('radar.official_api.build_opener') as opener:
            o=opener.return_value.open
            o.side_effect=TimeoutError()
            with self.assertRaises(TimeoutError):fetch(spec('02'),'fake-key')
            self.assertEqual(o.call_count,1)
    def test_auth_failure_not_retried(self):
        with patch('radar.official_api.build_opener') as opener:
            o=opener.return_value.open
            o.side_effect=HTTPError('https://openapi.q-net.or.kr/',403,'denied',{},None)
            with self.assertRaises(HTTPError):fetch(spec('03'),'fake-key')
            self.assertEqual(o.call_count,1)
    def test_exhausted_timeout_sanitized(self):
        with patch.dict('os.environ',{'DATA_GO_KR_SERVICE_KEY':'fake-key'},clear=True),patch('radar.official_api.build_opener') as opener:
            o=opener.return_value.open
            o.side_effect=TimeoutError('sensitive')
            self.assertEqual(probe(spec('03')),('timeout',[]))
            self.assertEqual(o.call_count,2)
