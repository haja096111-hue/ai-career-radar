import unittest,json
from pathlib import Path
from radar.identity import same_event
from radar.archive import reconcile
from radar.data_quality import apply_quality_holds,audit_quality,identities
from radar.domestic_parser import inspect_domestic
from radar.source_types import html_page
from radar.schema import validate_dataset
T='2026-12-09T16:37:00+09:00'
class Phase13QualityTests(unittest.TestCase):
    def test_real_catalog_historical_preservation(self):
        d=json.loads((Path(__file__).resolve().parents[1]/'site/data.json').read_text())
        old=d['items']
        rows,_,_=reconcile(old,[],[],{},T,T[:10])
        apply_quality_holds(rows,T)
        q=audit_quality(rows,old)
        self.assertEqual(q['missing_ids'],0)
        self.assertEqual(identities(rows),identities(old))
        validate_dataset(dict(d,items=rows))
        self.assertLessEqual(len(rows),len(old))
    def test_verified_name_variants(self):
        a={'title':'[총상금 2천만원] 비비드 RE: PLAY 6개 IP로 만드는 AI 영상 공모전','start':'2026-10-30','deadline':'2026-12-13','url':'https://example.org/a'}
        b=dict(a,title='VIVID RE: PLAY - 총상금 2천만원 AI 영상 창작 공모전',url='https://example.org/b')
        self.assertTrue(same_event(a,b))
        a=dict(a,title='YBM 부스터 AI영상 공모전',start='2026-11-26',deadline='2026-12-20')
        b=dict(a,title='수능 영어 부스터 AI영상 공모전',url='https://example.org/b')
        self.assertTrue(same_event(a,b))
        self.assertFalse(same_event(a,dict(b,start='2027-11-26',deadline='2027-12-20')))
        self.assertFalse(same_event(a,dict(b,title='다른 부스터 AI영상 공모전')))
    def test_contaminated_related_profile_not_eligible(self):
        title='아름다운 숲 사진 공모전'
        body='<h1>'+title+'</h1><p>접수기간 2026.12.01 ~ 2026.12.20</p><p>참가자격: 국민 누구나, 개인 참가</p><p>숲 사진 작품 제출</p><p>졸업논문에서 AI 모델 구현 및 협업 경험</p>'
        row,obs=inspect_domestic(html_page(body.encode()),title,'fixture','https://example.org/a',T[:10])
        self.assertIsNone(row)
        x={'id':'a','title':title,'ai_evidence':'졸업논문에서 AI 모델 구현','status':'open','freshness':'confirmed','history':[]}
        apply_quality_holds([x],T)
        self.assertEqual(x['status'],'restricted');self.assertTrue(x['quality_hold'])
        self.assertEqual(x['id'],'a')
        apply_quality_holds([x],T);self.assertEqual(len(x['history']),1)
    def test_real_ai_submission_not_blocked(self):
        title='미래도시 아이디어 공모전'
        body='<h1>'+title+'</h1><p>접수기간 2026.12.01 ~ 2026.12.20</p><p>참가자격: 국민 누구나, 개인 참가</p><p>생성형 AI 활용 아이디어 기획서를 제출합니다.</p>'
        row,obs=inspect_domestic(html_page(body.encode()),title,'fixture','https://example.org/a',T[:10])
        self.assertIsNotNone(row)
