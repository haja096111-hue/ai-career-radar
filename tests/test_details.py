import unittest
from radar.details import extract_details,extract_notice
from radar.source_types import html_page
from radar.schema import validate_dataset
from radar.archive import reconcile
from test_collector import sample
URL='https://example.org/notice'
class DetailsTests(unittest.TestCase):
    def test_korean_labels(self):
        d=extract_details(['주최: 테스트기관','필수 제출물','프로그램 및 시연 영상','심사 기준: 기술성 50%, 활용성 50%','참가비: 무료','저작권: 참가자에게 귀속'],URL)
        self.assertEqual(d['organizer']['text'],'테스트기관')
        self.assertEqual(d['submission']['text'],'프로그램 및 시연 영상')
        self.assertEqual(d['fee']['text'],'무료')
        self.assertEqual(d['judging']['url'],URL)
        self.assertNotIn('certificate',d)
    def test_english_labels(self):
        d=extract_details(['Submission Requirements','Working demo and source code','Judging Criteria','Innovation and usability','Intellectual Property: entrants retain ownership','Infohazard review','Do not publish until review finishes'],URL)
        self.assertIn('submission',d);self.assertIn('rights',d)
        self.assertEqual(d['publication']['text'],'Do not publish until review finishes')
    def test_no_guess_from_incidental_text(self):
        self.assertEqual(extract_details(['A prize is possible','AI may be useful','Free tools available'],URL),{})
    def test_related_notice_excluded(self):
        p=html_page('<h1>AI 공모전</h1><p>주최: 테스트기관</p><h2>관련 공모전</h2><p>상금: 500만원</p>'.encode())
        d=extract_notice(p,'AI 공모전',URL)
        self.assertNotIn('prizes',d)
        self.assertEqual(extract_notice(p,'다른 AI 대회',URL),{})
    def test_evidence_schema_and_archive(self):
        d=sample();x=d['items'][0];x['notice_details']=extract_details(['참가비: 무료'],URL)
        validate_dataset(d)
        changed=dict(x,notice_details=extract_details(['참가비: 1000원'],URL))
        out,_,_=reconcile([x],[],[changed],{},'2026-12-03T18:00:00+09:00','2026-12-03')
        self.assertEqual(out[0]['notice_details']['fee']['text'],'1000원')
        self.assertTrue(any('notice_details' in e.get('changes',{}) for e in out[0]['history']))
    def test_invalid_evidence_url(self):
        d=sample();d['items'][0]['notice_details']={'fee':{'text':'무료','label':'참가비','url':'javascript:alert(1)'}}
        with self.assertRaises(ValueError):validate_dataset(d)
if __name__=='__main__':unittest.main()
