import json,sqlite3,tempfile,unittest
from pathlib import Path
from radar.catalog_db import build,verify
from radar.parser import Page,inspect_detail
from radar.schema import validate_dataset
from radar.archive import reconcile
class Phase13DatabaseTests(unittest.TestCase):
    def test_lossless_actual_catalog(self):
        d=json.loads((Path(__file__).resolve().parents[1]/'site/data.json').read_text())
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'catalog.sqlite3';r=build(d,p)
            self.assertTrue(r['lossless']);self.assertEqual(r['notices'],len(d['items']))
            self.assertEqual(r['identities'],len({i for x in d['items'] for i in [x['id'],*x.get('alias_ids',[])]}))
            with sqlite3.connect(p) as c:
                self.assertEqual(verify(c,d),r)
                c.execute('DELETE FROM identities')
                with self.assertRaises(ValueError):verify(c,d)
    def test_matched_notice_evidence(self):
        p=Page();p.feed('<h1>AI 영상 공모전</h1><p>접수기간: 2026.12.01 ~ 2026.12.20</p><p>참가자격: 국민 누구나, 개인 참가</p>')
        row,_=inspect_detail(p,'AI 영상 공모전','fixture','https://example.org/a','2026-12-09')
        self.assertEqual(row['ai_evidence'],'AI 영상 공모전')
        self.assertIn('2026.12.20',row['application_evidence'])
        self.assertEqual(row['evidence_origin']['url'],row['url'])
    def test_unrelated_notice_not_evidence(self):
        p=Page();p.feed('<h1>다른 AI 영상 공모전</h1><p>접수기간: 2026.12.01 ~ 2026.12.20</p><p>참가자격: 국민 누구나</p>')
        self.assertIsNone(inspect_detail(p,'AI 그림 공모전','fixture','https://example.org/a','2026-12-09')[0])
    def test_no_stale_provenance_on_changed_date(self):
        p=Page();p.feed('<h1>AI 영상 공모전</h1><p>접수기간: 2026.12.01 ~ 2026.12.20</p><p>참가자격: 국민 누구나</p>')
        row,_=inspect_detail(p,'AI 영상 공모전','fixture','https://example.org/a','2026-12-09')
        new=dict(row,deadline='2026-12-25')
        for k in ('evidence_origin','ai_evidence','application_evidence'):new.pop(k)
        out,_,_=reconcile([row],[],[new],{},'2026-12-09T17:00:00+09:00','2026-12-09')
        self.assertNotIn('evidence_origin',out[0])
        self.assertFalse(out[0].get('application_evidence'))
