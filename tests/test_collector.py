import copy, datetime as dt, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from radar.parser import Page, parse_detail
from radar.pipeline import selftest, dedup_key, main
from radar.schema import validate_dataset, atomic_write

ROOT=Path(__file__).resolve().parents[1]
def sample():
    return {'items':[{'id':'fixture','title':'AI 그림 공모전','source':'테스트','url':'https://example.org/contest','start':'2026-12-01','deadline':'2026-12-20','category':'AI 이미지·디자인','eligibility':'대한민국 국민 누구나','region':'전국·지역 제한 미기재','verified':True,'first_seen':'2026-12-03T09:00:00+09:00','last_seen':'2026-12-03T09:00:00+09:00'}],'sources':[{'name':'테스트','url':'https://example.org'}],'results':[{'name':'테스트','ok':True,'count':1,'error':''}],'updated':'2026-12-03T09:00:00+09:00','last_success':'2026-12-03T09:00:00+09:00','added':1}
class SchemaTests(unittest.TestCase):
    def test_live_snapshot(self):
        validate_dataset(json.loads((ROOT/'site/data.json').read_text(encoding='utf-8')))
    def test_valid(self):
        validate_dataset(sample())
    def test_duplicate(self):
        d=sample();d['items']*=2
        with self.assertRaises(ValueError):validate_dataset(d)
    def test_invalid_date(self):
        d=sample();d['items'][0]['deadline']='2026-02-30'
        with self.assertRaises(ValueError):validate_dataset(d)
    def test_reversed_dates(self):
        d=sample();d['items'][0]['deadline']='2026-11-30'
        with self.assertRaises(ValueError):validate_dataset(d)
    def test_bad_url(self):
        d=sample();d['items'][0]['url']='javascript:alert(1)'
        with self.assertRaises(ValueError):validate_dataset(d)
    def test_bad_type(self):
        d=sample();d['items'][0]['verified']='true'
        with self.assertRaises(ValueError):validate_dataset(d)
    def test_atomic_validation_preserves_old_file(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'data.json'
            atomic_write(path,sample());before=path.read_bytes()
            d=sample();d['items'][0]['deadline']='invalid'
            with self.assertRaises(ValueError):atomic_write(path,d)
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(list(Path(td).iterdir()),[path])
class ParserTests(unittest.TestCase):
    def test_existing_regressions(self):
        selftest()
    def test_parser_korean(self):
        p=Page();p.feed('<h1>AI 영상 공모전</h1><p>접수기간 2026년 12월 1일 ~ 12월 20일</p><p>참가자격: 대한민국 국민 누구나, 개인 또는 팀</p>')
        r=parse_detail(p,'AI 영상 공모전','테스트','https://example.org','2026-12-03')
        self.assertEqual(r['deadline'],'2026-12-20')
        self.assertEqual(r['category'],'AI 영상·숏폼')
    def test_dedup(self):
        a=sample()['items'][0];b=dict(a,title='[기관] '+a['title'])
        self.assertEqual(dedup_key(a),dedup_key(b))
class PipelineTests(unittest.TestCase):
    def test_total_outage_preserves_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'data.json';d=sample();atomic_write(path,d)
            result={'name':'테스트','ok':False,'count':0,'error':'timeout'}
            fixed=dt.datetime.fromisoformat('2026-12-04T09:00:00+09:00')
            with patch('radar.pipeline.SOURCES',[('테스트','https://example.org','x')]),patch('radar.pipeline.SEEDS',[]),patch('radar.pipeline.collect',return_value=(result,[])),patch('radar.pipeline.now',return_value=fixed):
                main(path)
            new=json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(len(new['items']),1)
            self.assertEqual(new['items'][0]['id'],d['items'][0]['id'])
            self.assertEqual(new['items'][0]['last_seen'],d['items'][0]['last_seen'])
            self.assertEqual(new['items'][0]['freshness'],'unconfirmed')
            self.assertEqual(new['last_success'],d['last_success'])
            self.assertFalse(new['results'][0]['ok'])
            self.assertEqual(new['added'],0)
    def test_successful_refresh(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'data.json';d=sample();atomic_write(path,d)
            item=dict(d['items'][0],id='new',title='AI 개발 공모전',url='https://example.org/new')
            result={'name':'테스트','ok':True,'count':1,'error':''}
            with patch('radar.pipeline.SOURCES',[('테스트','https://example.org','x')]),patch('radar.pipeline.SEEDS',[]),patch('radar.pipeline.collect',return_value=(result,[item])):
                main(path)
            new=json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual({x['id'] for x in new['items']},{'fixture','new'})
            self.assertEqual(new['added'],1)
if __name__=='__main__':
    unittest.main()
