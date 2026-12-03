import unittest
from radar.domestic_parser import candidate,inspect_domestic
from radar.source_types import html_page,Source
from radar.adapter import collect
from radar.domestic import DOMESTIC
DAY='2026-12-03'
TITLE='서울 미래도시 아이디어 공모전'
def check(body,title=TITLE):
    return inspect_domestic(html_page(('<h1>'+title+'</h1>'+body).encode()),title,'fixture','https://example.org/contest/1',DAY)
GOOD='<p>[접수기간] 2026.12.01 ~ 2026.12.20</p><p>[참가자격] 대한민국 국민 누구나, 개인 또는 3인 이내 팀</p><p>생성형 AI 활용 아이디어 기획서를 제출합니다.</p><p>총상금 100만원</p>'
class DomesticTests(unittest.TestCase):
    def test_general_title_ai_permitted(self):
        row,obs=check(GOOD)
        self.assertEqual(obs['state'],'confirmed');self.assertEqual(row['deadline'],'2026-12-20')
        self.assertEqual(row['verified'],True)
    def test_general_title_not_ai(self):
        self.assertIsNone(check(GOOD.replace('생성형 AI 활용',''))[0])
    def test_ai_prohibition(self):
        self.assertEqual(check(GOOD+'<p>AI 사용 금지</p>')[1]['state'],'restricted')
    def test_no_submission(self):
        self.assertIsNone(check(GOOD.replace('아이디어 기획서를 제출합니다.','도구를 체험합니다.'))[0])
    def test_early_close(self):
        self.assertEqual(check('<p>조기 마감</p>'+GOOD)[1]['state'],'closed_explicit')
    def test_only_student(self):
        self.assertIsNone(check(GOOD.replace('대한민국 국민 누구나, 개인 또는 3인 이내 팀','대학생만'))[0])
    def test_professional_only_not_public(self):
        row,obs=check(GOOD.replace('대한민국 국민 누구나, 개인 또는 3인 이내 팀','관련 분야 전문가 누구나 참여 가능, 개인 참여 원칙'))
        self.assertIsNone(row);self.assertEqual(obs['state'],'restricted')
    def test_professional_and_general_allowed(self):
        row,obs=check(GOOD.replace('대한민국 국민 누구나, 개인 또는 3인 이내 팀','관련 분야 전문가 누구나 및 일반인, 개인 참여 가능'))
        self.assertIsNotNone(row)
        self.assertIn('AI 활용',row['ai_evidence'])
    def test_team_required(self):
        self.assertIsNone(check(GOOD.replace('개인 또는 3인 이내 팀','3인 이상 팀 필수'))[0])
    def test_regional_residency(self):
        self.assertIsNone(check(GOOD.replace('대한민국 국민 누구나','서울시 거주 시민 누구나'))[0])
    def test_stage_not_application(self):
        self.assertIsNone(check(GOOD.replace('접수기간','본선 제출기간'))[0])
    def test_unmatched_heading(self):
        row,obs=inspect_domestic(html_page(('<h1>다른 대회</h1>'+GOOD).encode()),TITLE,'fixture','https://example.org/contest/1',DAY)
        self.assertIsNone(row)
    def test_reject_promotions(self):
        for t in ['AI 공모전 수상자 발표','AI 공모전 댓글 이벤트','AI 연습용 경진대회','AI 공모전 참가 후기']:
            self.assertFalse(candidate(t,True),t)
    def test_operator_host_whitelist(self):
        source=Source('fixture','https://example.org/list',r'^/contest/\d+$',broad=True,discovery_urls=('https://operator.example/list',))
        pages={'https://operator.example/list':'<a href="https://example.org/contest/1">'+TITLE+'</a><a href="https://evil.example/contest/2">'+TITLE+'</a>','https://example.org/list':'<p>empty</p>','https://example.org/contest/1':'<h1>'+TITLE+'</h1>'+GOOD}
        class Fake:
            def __init__(self,url):pass
            def get(self,url,*args):return pages[url].encode(),'utf-8',url
        result,rows=collect(source,DAY,client_factory=Fake)
        self.assertEqual(len(rows),1);self.assertEqual(result['operator_links'],1)
    def test_descriptors_unique(self):
        self.assertEqual(len({s.name for s in DOMESTIC}),len(DOMESTIC))
        self.assertTrue(all(s.url.startswith('https://') for s in DOMESTIC))
if __name__=='__main__':unittest.main()
