import unittest
from radar.eligibility import restriction_reason,clean_evidence
from radar.identity import same_event
from radar.archive import reconcile
from radar.parser import cat
class QualityRecoveryTests(unittest.TestCase):
    def test_explicit_restrictions(self):
        for s in ['대학생, 일반인 / 현직자 등 일반인 참여 불가','국내외 학부생 및 대학원생 개인 또는 4인 이하 팀','누구나 / 만 19~39세 청년','제한 없음 / 중앙대학교 K-MOOC 강좌를 이수한 누구나']:
            self.assertTrue(restriction_reason(s),s)
        for s in ['국민 누구나, 개인 또는 4인 이하 팀','대학생, 직장인/일반인','만 14세 이상 누구나']:
            self.assertFalse(restriction_reason(s),s)
    def test_related_cards_excluded(self):
        self.assertEqual(clean_evidence('대학생 누구나 / ▶ 접수 12.03~12.14 심사 01.07~01.09 일반인'),'대학생 누구나 /')
    def test_verified_duplicates_retain_aliases(self):
        def row(id,title,start):
            return dict(id=id,title=title,start=start,deadline='2026-12-20',source='fixture',url='https://example.org/'+id,verified=True,eligibility='국민 누구나',region='전국',category='공모전')
        a=row('a','2026 제5회 대국민 K-water AI 경진대회','2026-11-25')
        b=row('b','제5회 대국민 K-water AI 경진대회','2026-11-20')
        self.assertTrue(same_event(a,b))
        out,_,_=reconcile([a,b],[],[],{},'2026-12-07T09:00:00+09:00','2026-12-07')
        self.assertEqual(len(out),1);self.assertEqual(out[0]['alias_ids'],['b'])
        self.assertEqual(len(out[0]['source_urls']),2)
        self.assertFalse(same_event(a,dict(b,deadline='2027-12-20',start='2027-11-20')))
    def test_categories_precede_generic_ai_words(self):
        self.assertEqual(cat('AI 데이터 분석 자격시험'),'자격증')
        self.assertEqual(cat('AI 서비스 개발 지원사업'),'지원사업')
