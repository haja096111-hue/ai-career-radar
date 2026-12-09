import unittest,json
from pathlib import Path
from radar.eligibility import restriction_reason,item_restriction
from radar.data_quality import apply_quality_holds,audit_quality
from radar.archive import reconcile
from radar.domestic_parser import inspect_domestic
from radar.source_types import html_page
from radar.parser import inspect_detail
T='2026-12-09T17:30:00+09:00'
class EligibilityConditionsTests(unittest.TestCase):
    def test_generic_badge_does_not_override_customer_requirement(self):
        self.assertTrue(restriction_reason('제한 없음 / 사학연금 가입 고객(재직 교직원 및 연금수급자) - 개인 단위 참여'))
    def test_priority_is_conditional_not_universal(self):
        self.assertTrue(restriction_reason('일반인, 대학생, 기타 / 1순위 중부대학교 재학생 - 2순위 금산 청년'))
        self.assertTrue(restriction_reason('누구나 / 팀당 3~5명'))
        self.assertFalse(restriction_reason('대한민국 국민 누구나, 개인 또는 최대 4인 팀'))
        self.assertFalse(restriction_reason('누구나 / 팀 구성 3인 이하'))
        self.assertFalse(restriction_reason('누구나 / 팀당 4명 이내'))
    def test_both_parsers_reject_narrower_conditions(self):
        title='AI 영상 공모전'
        html='<h1>'+title+'</h1><p>접수기간: 2026.12.01 ~ 2026.12.20</p><p>참가자격: 제한 없음 / 사학연금 가입 고객(재직 교직원 및 연금수급자)</p><p>AI 영상 작품 제출</p>'
        for inspect in (inspect_domestic,inspect_detail):
            row,obs=inspect(html_page(html.encode()),title,'test','https://example.org/a',T[:10])
            self.assertIsNone(row)
    def test_actual_catalog_preservation(self):
        d=json.loads((Path(__file__).resolve().parents[1]/'site/data.json').read_text())
        old=d['items'];rows,_,_=reconcile(old,[],[],{},T,T[:10])
        apply_quality_holds(rows,T)
        self.assertEqual(audit_quality(rows,old)['missing_ids'],0)
        for x in rows:
            if x.get('eligibility_condition'):
                self.assertNotIn(x['status'],('open','upcoming'))
    def test_condition_preserved_in_history(self):
        x={'id':'a','title':'AI 영상 공모전','eligibility':'제한 없음 / 사학연금 가입 고객','status':'open','freshness':'confirmed','history':[]}
        apply_quality_holds([x],T);apply_quality_holds([x],T)
        self.assertEqual(x['status'],'restricted')
        self.assertEqual(len(x['history']),1)
        self.assertTrue(x['eligibility_condition'])
