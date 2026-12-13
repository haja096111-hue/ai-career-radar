import unittest
from radar.gangwon_board import gangwon_links
class GangwonBoardTests(unittest.TestCase):
    def test_observed_anchor_and_nested_title(self):
        html='<a onclick="goPage(273625); return false;">AI <span>공모전</span></a>'
        self.assertEqual(gangwon_links(html.encode(),'utf-8'),[('/portal/bulletin/notification?articleSeq=273625','AI 공모전')])
    def test_reject_other_scripts_and_nonpositive_ids(self):
        html=''.join('<a onclick="'+s+'">공모전</a>' for s in ['goPage(0); return false;','goPage(3); evil(); return false;','goPage(-2); return false;','goPage(1234567890123); return false;','goPage(3);'])
        self.assertEqual(gangwon_links(html.encode(),'utf-8'),[])
