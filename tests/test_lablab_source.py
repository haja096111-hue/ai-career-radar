import unittest
from radar.global_sources import GLOBAL
from radar.global_collector import event_url
class LablabSourceTests(unittest.TestCase):
    def test_only_same_host_event(self):
        s=next(s for s in GLOBAL if s.name=='lablab.build')
        self.assertEqual(event_url(s,s.url,'/ai-hackathons/ai-genesis-2026?enroll=true'),'https://lablab.build/ai-hackathons/ai-genesis-2026')
        for u in ('/ai-hackathons/','/login','https://evil.example/ai-hackathons/test','/ai-hackathons/test/rules'):
            self.assertIsNone(event_url(s,s.url,u))
        self.assertLessEqual(s.max_details,6)
