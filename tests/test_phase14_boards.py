import unittest
from radar.domestic import PHASE14_BOARDS,DOMESTIC
from radar.adapter import safe_link,pagination_links
from radar.source_types import html_page
from radar.adapter import relevant

class Phase14BoardTests(unittest.TestCase):
    def test_incheon(self):
        s=PHASE14_BOARDS[0]
        self.assertTrue(safe_link(s.url,'/IC020901/viewPssrpGuidance?pssrpSn=74&visitYn=true',s,True))
        self.assertIsNone(safe_link(s.url,'/IC020901?curPage=2',s,True))
        self.assertIsNone(safe_link(s.url,'https://evil.example/IC020901/viewPssrpGuidance?pssrpSn=74',s,True))
    def test_gangwon(self):
        s=PHASE14_BOARDS[1]
        self.assertTrue(safe_link(s.url,'?articleSeq=272453&boardCode=BDAADD02&mode=view',s,True))
        self.assertIsNone(safe_link(s.url,'?articleSeq=0&pageIndex=2',s,True))
        self.assertIsNone(safe_link(s.url,'?pageIndex=2',s,True))
        self.assertFalse(relevant('공모전 수상자 발표',s))
    def test_bounded_unique_config(self):
        self.assertEqual(len({s.name for s in DOMESTIC}),len(DOMESTIC))
        for s in PHASE14_BOARDS:
            self.assertLessEqual(s.max_pages,2)
            self.assertLessEqual(s.max_details,6)
            self.assertFalse(s.seed_links)
