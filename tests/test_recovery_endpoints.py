import unittest
from radar.domestic import DOMESTIC
from radar.adapter import safe_link
class RecoveryEndpointTests(unittest.TestCase):
    def test_bipa_canonical_board(self):
        s=next(s for s in DOMESTIC if s.name=='부산정보산업진흥원')
        self.assertEqual(s.url,'https://bipa.kr/board/business/list')
        self.assertEqual(safe_link(s.url,'/board/business/view?seq=84829',s,True),'https://bipa.kr/board/business/view?seq=84829')
        self.assertIsNone(safe_link(s.url,'https://evil.example/board/business/view?seq=84829',s,True))
    def test_aice_notice_seed(self):
        s=next(s for s in DOMESTIC if s.name=='AICE 자격시험')
        self.assertEqual(s.url,'https://aice.study/board/notice/list')
        for url,title in s.seed_links:
            self.assertEqual(safe_link(s.url,url,s,True),url)
            self.assertTrue(title)
