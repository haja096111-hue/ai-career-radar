import unittest
from datetime import datetime
from radar.global_parser import to_kst, period, eligibility, inspect_global
from radar.global_collector import event_url,collect_global
from radar.source_types import Source,html_page
from radar.archive import reconcile
from radar.schema import validate_dataset
from test_collector import sample

TITLE='Global AI Hackathon'
URL='https://fixture-global.devpost.com/'
OV='<h1>'+TITLE+'</h1><p>Online</p><p>Worldwide AI hackathon. Submit a working model and demo.</p>'
RULE='<h1>Official Rules</h1><p>Submission Period: December 1, 2026 (9:00 am Pacific Time) – December 7, 2026 (5:00 pm Eastern Time)</p><h2>Eligibility</h2><p>Individuals who are of legal age may participate worldwide, excluding North Korea, Russia and Iran. Individuals or teams may submit.</p><h2>How to Enter</h2><p>Submit a project.</p>'
def page(s):return html_page(s.encode())
def check(rule=RULE,ov=OV):
    return inspect_global(page(ov),page(rule),TITLE,'Devpost AI',URL,'2026-12-03')
class GlobalTests(unittest.TestCase):
    def test_pacific_winter(self):
        self.assertEqual(to_kst('December 4, 2026 2:00 pm Pacific Time').isoformat(),'2026-12-05T07:00:00+09:00')
    def test_dst_summer(self):
        self.assertEqual(to_kst('July 1, 2026 2:00 pm Pacific Time').isoformat(),'2026-07-02T06:00:00+09:00')
    def test_aoe(self):
        self.assertEqual(to_kst('December 11, 2026 11:59 pm AoE').isoformat(),'2026-12-12T20:59:00+09:00')
    def test_offset(self):
        self.assertEqual(to_kst('2026-12-07T17:00:00-05:00').isoformat(),'2026-12-08T07:00:00+09:00')
    def test_unknown_time(self):
        for value in ('December 7, 2026','December 7, 2026 5:00 pm CST','November 1, 2026 1:30 am Pacific Time'):
            with self.assertRaises(ValueError):to_kst(value)
    def test_confirmed(self):
        row,reason=check();self.assertIsNotNone(row,reason)
        self.assertEqual(row['deadline'],'2026-12-08')
        self.assertEqual(row['deadline_at'],'2026-12-08T07:00:00+09:00')
        self.assertEqual(row['scope'],'global')
        d=sample();d['items']=[row];validate_dataset(d)
    def test_south_korea_excluded(self):
        self.assertIsNone(check(RULE.replace('North Korea','South Korea'))[0])
    def test_student_only(self):
        self.assertIsNone(check(RULE.replace('Individuals who are of legal age','Students only. Individuals who are of legal age'))[0])
    def test_partner_only(self):
        self.assertIsNone(check(RULE.replace('Individuals who are of legal age','MSP partner. Individuals who are of legal age'))[0])
    def test_no_global_evidence(self):
        self.assertIsNone(check(RULE.replace('worldwide',''),OV.replace('Worldwide',''))[0])
    def test_no_online(self):
        self.assertIsNone(check(ov=OV.replace('Online','On-site'))[0])
    def test_onsite_final(self):
        self.assertIsNone(check(RULE.replace('Submit a project.','In-person final attendance is mandatory. Submit a project.'))[0])
    def test_no_individual(self):
        self.assertIsNone(check(RULE.replace('Individuals who are of legal age','Teams').replace('Individuals or teams','Teams'))[0])
    def test_judging_not_submission(self):
        self.assertIsNone(check(RULE.replace('Submission Period','Judging Period'))[0])
    def test_date_only(self):
        self.assertIsNone(check(RULE.replace(' (5:00 pm Eastern Time)',''))[0])
    def test_exact_lifecycle(self):
        row,_=check()
        rows,_,_=reconcile([],[],[row],{},'2026-12-08T07:01:00+09:00','2026-12-08')
        self.assertEqual(rows[0]['status'],'closed')
    def test_reject_foreign_host(self):
        spec=Source('Devpost AI','https://devpost.com/c/artificial-intelligence','x',global_kind='devpost')
        for u in ('https://foo.devpost.com.evil.org/','https://help.devpost.com/','https://foo.devpost.com:8080/','https://foo.devpost.com/projects','https://foo.devpost.com@evil.org/'):
            self.assertIsNone(event_url(spec,spec.url,u))
    def test_global_adapter_with_rules_and_review(self):
        spec=Source('Devpost AI','https://devpost.com/c/artificial-intelligence','x',global_kind='devpost',seed_links=((URL,TITLE),('https://restricted.devpost.com/',TITLE)))
        class Fake:
            def __init__(self,url):pass
            def get(self,url,*args):
                if url==spec.url:s='<a href="'+URL+'">'+TITLE+'</a>'
                elif url.endswith('/rules'):s=RULE if 'fixture-global' in url else RULE.replace('North Korea','South Korea')
                else:s=OV
                return s.encode(),'utf-8',url
        result,rows=collect_global(spec,'2026-12-03',client_factory=Fake)
        self.assertEqual(len(rows),1);self.assertEqual(len(result['review_candidates']),1)
        self.assertEqual(result['observations']['https://restricted.devpost.com/']['state'],'restricted')
class LiveFormatTests(unittest.TestCase):
    def test_apart_explicit_faq(self):
        from radar.apart_parser import inspect_apart
        p=page('<h1>Agent Attribution Hackathon</h1><p>Starts Dec 11, 2026</p><p>Build tools for AI agents. Work solo and submit a research report. The Sprint is open globally and runs online. Submissions close Sunday, December 13 at 11:59 PM Anywhere on Earth.</p>')
        x,reason=inspect_apart(p,'Agent Attribution Hackathon','Apart Research','https://apartresearch.com/sprints/agent-attribution-2026','2026-12-03')
        self.assertIsNotNone(x,reason);self.assertEqual(x['deadline_at'],'2026-12-14T20:59:00+09:00')
        self.assertEqual(x['start_precision'],'date');self.assertNotIn('start_at',x)
        d=sample();d['items']=[x];validate_dataset(d)
        rows,_,_=reconcile([],[],[x],{},'2026-12-03T18:00:00+09:00','2026-12-03')
        self.assertEqual(rows[0]['status'],'upcoming')
    def test_apart_ambiguous_without_global(self):
        from radar.apart_parser import inspect_apart
        p=page('<h1>AI Hackathon</h1><p>Starts Dec 11, 2026</p><p>Work solo and submit a research report. Runs online. Submissions close Sunday, December 13 at 11:59 PM AoE.</p>')
        self.assertIsNone(inspect_apart(p,'AI Hackathon','Apart Research','https://apartresearch.com/sprints/test','2026-12-03')[0])
    def test_manual_evidence_not_falsely_confirmed(self):
        import json
        from pathlib import Path
        data=json.loads((Path(__file__).resolve().parents[1]/'radar/recovery/global_reviewed.json').read_text())
        x=data['items'][0];d=sample();d['items']=[x];validate_dataset(d)
        rows,_,_=reconcile([],[x],[],{},'2026-12-03T18:00:00+09:00','2026-12-03')
        self.assertEqual(rows[0]['freshness'],'unconfirmed')
        self.assertEqual(rows[0]['reviewed_at'],'2026-12-03')
        self.assertNotIn('last_verified_at',rows[0])
    def test_manual_review_never_revives_restricted(self):
        import json
        from pathlib import Path
        x=json.loads((Path(__file__).resolve().parents[1]/'radar/recovery/global_reviewed.json').read_text())['items'][0]
        rows,_,_=reconcile([],[x],[],{x['url']:{'state':'restricted'}},'2026-12-03T18:00:00+09:00','2026-12-03')
        self.assertEqual(rows[0]['status'],'restricted')
if __name__=='__main__':unittest.main()
