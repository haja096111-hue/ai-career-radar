import unittest,json
from pathlib import Path
from radar.ybm_notice import inspect,URL,TITLE,SOURCE
from radar.source_types import html_page
from radar.archive import reconcile
from radar.data_quality import audit_quality
from radar.schema import validate_dataset
HTML='<h1>부스터 AI영상 공모전</h1><h2>공모 개요</h2><p>참가 자격</p><p>만 14세 이상 누구나 (2012년 11월 26일 이전 출생자)</p><p>참가 형태</p><p>1인 1작품만 출품 가능 / 중복 출품 불가</p><p>공모 접수</p><p>11월 26일(목) ~ 12월 20일(일)</p><p>1차 심사</p><p>12월 21일 ~ 12월 31일</p><h3>심사 기준</h3><p>총 상금 500만 원</p><p>상업적 이용이 가능한 생성형 AI 서비스 사용 필수</p><p>수상작 발표일(2027.1.14)로부터 3년간 활용</p>'
T='2026-12-09T17:30:00+09:00'
def parse(h=HTML,url=URL):return inspect(html_page(h.encode()),TITLE,SOURCE,url,T[:10])
class YBMNoticeTests(unittest.TestCase):
    def test_extract(self):
        row,obs=parse()
        self.assertEqual(obs['state'],'confirmed')
        self.assertEqual((row['start'],row['deadline']),('2026-11-26','2026-12-20'))
        self.assertEqual(row['prize_total']['amount'],5000000)
        self.assertNotIn('deadline_at',row)
        self.assertEqual(row['evidence_origin']['url'],URL)
    def test_missing_or_changed_evidence_fails(self):
        for h in [HTML.replace('2027.1.14','2028.1.14'),HTML.replace('26일(목)','26일(금)'),HTML.replace('1인 1작품','팀 필수'),HTML.replace('2012년','2013년'),HTML.replace('생성형 AI 서비스 사용 필수','영상 제작')]:
            self.assertIsNone(parse(h)[0])
        self.assertIsNone(parse(url='https://example.org/')[0])
    def test_preserve_real_id_and_promote_source(self):
        d=json.loads((Path(__file__).resolve().parents[1]/'site/data.json').read_text())
        old=d['items'];row,_=parse()
        existing=next(x for x in old if x['id']=='977e198905285e1ff8465078')
        rows,added,_=reconcile(old,[],[row],{},T,T[:10])
        x=next(x for x in rows if x['id']==existing['id'])
        self.assertEqual(x['url'],URL);self.assertEqual(x['freshness'],'confirmed')
        self.assertTrue({s['url'] for s in existing['source_urls']}<={s['url'] for s in x['source_urls']})
        self.assertEqual(audit_quality(rows,old)['missing_ids'],0)
        self.assertEqual(added,0)
        validate_dataset(dict(d,items=rows))
