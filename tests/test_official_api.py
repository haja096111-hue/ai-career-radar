import unittest
from unittest.mock import patch
from radar.official_api import manifest,endpoint,decode,probe
class OfficialAPITests(unittest.TestCase):
    def test_registry(self):
        r=manifest();self.assertEqual(len(r['services']),20);self.assertEqual({x['id'] for x in r['pending']},{'05'})
        self.assertEqual(len({x['id'] for x in r['services']}),20)
        for s in r['services']:
            if s['id']!='01':endpoint(s['url'])
    def test_error_overrides_rows(self):
        self.assertEqual(decode(b'{"response":{"header":{"resultCode":"30"},"body":{"items":[{"title":"x"}]}}}','02'),('provider_error_30',[]))
    def test_json_xml(self):
        self.assertEqual(decode(b'{"data":[{"title":"x"}]}','02'),('ok',[{'title':'x'}]))
        self.assertEqual(decode(b'<response><header><resultCode>00</resultCode></header><body><items><item><title>x</title></item></items></body></response>','03'),('ok',[{'title':'x'}]))
    def test_empty_and_unknown(self):
        self.assertEqual(decode(b'{"data":[]}','02'),('empty',[]))
        with self.assertRaises(ValueError):decode(b'<html>Access denied</html>','02')
        with self.assertRaises(ValueError):decode(b'<!DOCTYPE x><x/>','02')
    def test_transport_safety(self):
        for url in ['http://apis.data.go.kr/a','https://evil.example/a','https://apis.data.go.kr/a?serviceKey=x','https://user@apis.data.go.kr/a']:
            with self.assertRaises(ValueError):endpoint(url)
    def test_missing_key_no_request(self):
        with patch.dict('os.environ',{},clear=True),patch('radar.official_api.fetch') as fetch:
            self.assertEqual(probe(manifest()['services'][1]),('missing_secret',[]));fetch.assert_not_called()
    def test_pending_no_request(self):
        s=next(s for s in manifest()['services'] if s['id']=='19')
        with patch('radar.official_api.fetch') as fetch:
            self.assertEqual(probe(s),('spec_pending',[]));fetch.assert_not_called()

class OfficialMapperTests(unittest.TestCase):
    def fixture(self):
        s=next(x for x in manifest()['services'] if x['id']=='02')
        r={'biz_pbanc_nm':'AI 개발 지원사업','detl_pg_url':'https://www.k-startup.go.kr/web/contents/bizpbanc-ongoing.do?pbancSn=123','pbanc_rcpt_bgng_dt':'20261201','pbanc_rcpt_end_dt':'20261231','aply_trgt_ctnt':'국민 누구나, 개인 신청 가능','supt_regin':'전국','rcrt_prgs_yn':'Y'}
        return s,r
    def test_mapper_and_restrictions(self):
        from radar.official_collect import map_row
        s,r=self.fixture()
        self.assertEqual(map_row(s,r,'2026-12-09')['category'],'지원사업')
        for change in [{'aply_trgt_ctnt':'대학생만'},{'biz_trgt_age':'만 39세 이하'},{'aply_excl_trgt_ctnt':'기업 제외 등 별도 확인'},{'detl_pg_url':'https://evil.example/a?pbancSn=1'},{'detl_pg_url':'https://www.k-startup.go.kr/a?serviceKey=secret'},{'pbanc_rcpt_end_dt':'20261231235959'},{'pbanc_rcpt_end_dt':'20261208'},{'rcrt_prgs_yn':'N'}]:
            self.assertIsNone(map_row(s,dict(r,**change),'2026-12-09'),change)
    def test_reference_and_license_not_published(self):
        from radar.official_collect import map_rows
        _,r=self.fixture()
        for id in ['03','09','13','17','19','20','21']:
            s=next(s for s in manifest()['services'] if s['id']==id)
            self.assertFalse(map_rows(s,[r],'2026-12-09')[0])
    def test_real_snapshot_dryrun_does_not_write(self):
        from radar.official_collect import dryrun,map_row
        s,r=self.fixture()
        a=dryrun([map_row(s,r,'2026-12-09')])
        self.assertEqual(a['missing_ids'],0)

class OfficialRuntimeTests(unittest.TestCase):
    def test_candidates_safe_and_not_automatically_verified(self):
        from radar.official_runtime import candidates,safe_notice
        spec=next(x for x in manifest()['services'] if x['id']=='10')
        r={'subject':'AI 기술 지원사업 공고','viewUrl':'https://www.msit.go.kr/view.do?id=123'}
        c=candidates(spec,[r,r]);self.assertEqual(len(c),1);self.assertEqual(c[0]['status'],'review')
        for url in ['https://evil.example/view?id=123','https://www.msit.go.kr/view?serviceKey=hidden','https://www.msit.go.kr/view?url=https://evil.example']:
            self.assertFalse(safe_notice(url,'10'))
    def test_reference_never_candidate(self):
        from radar.official_runtime import candidates
        spec=next(x for x in manifest()['services'] if x['id']=='20')
        self.assertEqual(candidates(spec,[{'title':'AI 연구','url':'https://www.msit.go.kr/view?id=123'}]),[])

    def test_direct_detail_checks_require_evidence(self):
        from radar.official_runtime import verify_candidates
        class Fake:
            def __init__(self,*args,**kwargs):pass
            def get(self,url):
                return ('<h1>AI 제조 공모전</h1><p>접수기간: 2026.12.01 ~ 2026.12.31</p><p>참가자격: 국민 누구나, 개인 참가</p><p>AI 기술 활용 결과물 제출</p>'.encode(),'utf-8',url)
        x={'id':'10','title':'AI 제조 공모전','url':'https://www.msit.go.kr/view?id=123','source':'과기정통부','status':'review'}
        found,obs,checked=verify_candidates({'candidates':[x]},'2026-12-09',Fake)
        self.assertEqual(checked,1);self.assertEqual(len(found),1);self.assertEqual(found[0]['verified'],True)
        class Restricted(Fake):
            def get(self,url):
                raw,enc,u=super().get(url)
                return raw.decode().replace('국민 누구나, 개인 참가','대학생만').encode(),enc,u
        self.assertFalse(verify_candidates({'candidates':[x]},'2026-12-09',Restricted)[0])

class KaggleTransportTests(unittest.TestCase):
    def test_read_only_sdk_endpoint_and_no_secret_in_url(self):
        import json
        from radar.official_api import kaggle,KAGGLE_LIST
        with patch.dict('os.environ',{'KAGGLE_API_TOKEN':'test-token'},clear=True),patch('radar.official_api.build_opener') as opener:
            response=opener.return_value.open.return_value.__enter__.return_value
            response.read.return_value=b'{"competitions":[{"ref":"ai-competition","title":"AI competition"}]}'
            state,rows=kaggle()
            self.assertEqual((state,len(rows)),('ok',1))
            req=opener.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url,KAGGLE_LIST)
            self.assertEqual(req.get_method(),'POST')
            self.assertEqual(req.get_header('Authorization'),'Bearer test-token')
            self.assertEqual(json.loads(req.data)['pageSize'],20)
    def test_error_not_false_success(self):
        from radar.official_api import kaggle
        with patch.dict('os.environ',{'KAGGLE_API_TOKEN':'test-token'},clear=True),patch('radar.official_api.build_opener') as opener:
            response=opener.return_value.open.return_value.__enter__.return_value
            response.read.return_value=b'{"code":401,"message":"denied"}'
            self.assertEqual(kaggle(),('http_401',[]))
            response.read.return_value=b'{"unrecognized":[]}'
            self.assertEqual(kaggle(),('schema_review',[]))
    def test_no_key_no_network(self):
        from radar.official_api import kaggle
        with patch.dict('os.environ',{},clear=True),patch('radar.official_api.build_opener') as opener:
            self.assertEqual(kaggle(),('missing_secret',[]))
            opener.assert_not_called()

class YouthPolicyTests(unittest.TestCase):
    def test_missing_key(self):
        s=next(x for x in manifest()['services'] if x['id']=='04')
        with patch.dict('os.environ',{},clear=True),patch('radar.official_api.fetch') as f:
            self.assertEqual(probe(s),('missing_secret',[]));f.assert_not_called()
    def test_schema_error_and_bounded_dedup(self):
        from radar.official_api import youth_rows
        self.assertEqual(youth_rows(b'{"resultCode":401,"result":{"youthPolicyList":[]}}'),('provider_error_401',[]))
        self.assertEqual(youth_rows(b'{"resultCode":200,"result":{}}'),('schema_review',[]))
        s=next(x for x in manifest()['services'] if x['id']=='04')
        body=b'{"resultCode":200,"result":{"youthPolicyList":[{"plcyNo":"20250623005400111114","plcyNm":"AI course"}]}}'
        with patch.dict('os.environ',{'YOUTH_POLICY_API_KEY':'test-only'},clear=True),patch('radar.official_api.fetch',return_value=body) as f:
            self.assertEqual(len(probe(s)[1]),1);self.assertEqual(f.call_count,15)
    def test_review_only_and_safe_link(self):
        from radar.official_collect import map_rows
        from radar.official_runtime import candidates,safe_notice,verify_candidates
        s=next(x for x in manifest()['services'] if x['id']=='04')
        row={'plcyNo':'20250623005400111114','plcyNm':'청년 자격증 지원','aplyUrlAddr':'https://evil.example'}
        c=candidates(s,[row,row]);self.assertEqual(len(c),1);self.assertEqual(c[0]['status'],'review')
        self.assertFalse(map_rows(s,[row],'2026-12-09')[0])
        self.assertEqual(verify_candidates({'candidates':c},'2026-12-09')[2],0)
        self.assertFalse(safe_notice(c[0]['url']+'?key=x','04'))
        self.assertEqual(candidates(s,[dict(row,plcyNo='../invalid')]),[])
        with patch.dict('os.environ',{'YOUTH_POLICY_API_KEY':'test-only'},clear=True):
            self.assertEqual(candidates(s,[dict(row,plcyNm='AI test-only')]),[])

class YouthExpansionTests(unittest.TestCase):
    def test_round_robin_and_paging(self):
        import json
        s=next(x for x in manifest()['services'] if x['id']=='04')
        def fake(spec,key):
            i=spec['params']['pageNum'];name=spec['params']['plcyNm']
            return json.dumps({'resultCode':200,'result':{'youthPolicyList':[{'plcyNo':name+str(i)+str(j),'plcyNm':name} for j in range(20)]}}).encode()
        with patch.dict('os.environ',{'YOUTH_POLICY_API_KEY':'test-only'},clear=True),patch('radar.official_api.fetch',side_effect=fake):
            state,rows=probe(s);self.assertEqual(state,'ok');self.assertEqual(len(rows),300);self.assertEqual(len({x['plcyNm'] for x in rows[:15]}),10)
    def test_condition_safety(self):
        from radar.youth_match import conditions,valid_conditions
        x=conditions({'sprtTrgtAgeLmtYn':'Y','sprtTrgtMinAge':'19','sprtTrgtMaxAge':'34','jobCd':'0013001','schoolCd':'0049010','zipCd':'26000,26290','aplyPrdSeCd':'0057001','aplyYmd':'20261201 ~ 20261231','operInstPicNm':'PRIVATE','addAplyQlfcCndCn':'PRIVATE'})
        self.assertEqual(x['age'],[19,34]);self.assertEqual(x['period'],'dated');self.assertTrue(valid_conditions(x));self.assertNotIn('PRIVATE',str(x))
        self.assertEqual(conditions({'sprtTrgtMinAge':'19','sprtTrgtMaxAge':'34','jobCd':'bogus','aplyPrdSeCd':'0057001','aplyYmd':'20261301 ~ 20261231'}),{'extra_review':True})
        self.assertFalse(valid_conditions(dict(x,secret='bad')))
    def test_qnet_retry_only_on_timeout(self):
        from radar.official_api import probe
        with patch('radar.official_api.probe_once',side_effect=[('timeout',[]),('ok',[{}])]) as f:
            self.assertEqual(probe({'id':'03'})[0],'ok');self.assertEqual(f.call_count,2)
        with patch('radar.official_api.probe_once',return_value=('timeout',[])) as f:
            self.assertEqual(probe({'id':'04'})[0],'timeout');self.assertEqual(f.call_count,1)

class EvidenceGateTests(unittest.TestCase):
    def row(self,id='10',suffix='123',title='AI 제조 공모전'):
        host={'10':'www.msit.go.kr','11':'www.mss.go.kr','02':'www.k-startup.go.kr'}[id]
        return {'id':id,'title':title,'url':'https://'+host+'/view?id='+suffix,'source':'test','status':'review'}
    def test_fair_bounded_queue_and_generic_contest(self):
        from radar.official_runtime import verification_queue,candidates
        rows=[self.row(suffix=str(i)) for i in range(10)]+[self.row('11'),self.row('02')]
        queue=list(verification_queue(rows))
        self.assertEqual([x['id'] for x in queue[:3]],['10','11','02'])
        self.assertEqual(len(queue),6)
        spec=next(x for x in manifest()['services'] if x['id']=='10')
        self.assertEqual(len(candidates(spec,[{'subject':'전국 아이디어 공모전','viewUrl':'https://www.msit.go.kr/view?id=123'}])),1)
    def test_expired_conflicting_and_redirect_are_not_promoted(self):
        from radar.official_runtime import verify_candidates
        row=self.row()
        class Fake:
            def __init__(self,*a,**kw):pass
            def get(self,url):
                return ('<h1>AI 제조 공모전</h1><p>접수기간: 2026.12.01 ~ 2026.12.31</p><p>참가자격: 국민 누구나, 개인 참가</p><p>AI 기술 활용 결과물 제출</p>'.encode(),'utf-8',url)
        for kind in ('expired','conflict','redirect','valid'):
            class Variant(Fake):
                def get(self,url):
                    raw,enc,u=super().get(url)
                    if kind=='conflict':raw+=b'<p>'+('접수기간: 2026.12.01 ~ 2026.12.20').encode()+b'</p>'
                    if kind=='redirect':u='https://www.msit.go.kr/view?id=999'
                    return raw,enc,u
            audit={};found,_,checked=verify_candidates({'candidates':[row]},'2027-01-01' if kind=='expired' else '2026-12-10',Variant,audit)
            self.assertEqual(checked,1)
            self.assertEqual(len(found),int(kind=='valid'))
            self.assertEqual(next(iter(audit.values())),{'expired':'closed','conflict':'date_conflict','redirect':'redirect_review','valid':'verified'}[kind])
    def test_youth_original_is_review_only(self):
        from radar.official_runtime import verify_candidates
        x={'id':'04','title':'청년 자격증 지원사업','url':'https://www.youthcenter.go.kr/youthPolicy/ythPlcyTotalSearch/ythPlcyDetail/20261101005400214673','source':'온통청년','status':'review','conditions':{'period':'rolling','extra_review':True}}
        class Fake:
            def __init__(self,*a,**kw):pass
            def get(self,url):
                return ('<h1>청년 자격증 지원사업</h1><p>신청기간: 2026.12.01 ~ 2026.12.31</p><p>지원대상: 국민 누구나, 개인 신청</p>'.encode(),'utf-8',url)
        audit={};found,_,checked=verify_candidates({'candidates':[x]},'2026-12-10',Fake,audit)
        self.assertEqual((found,checked),([],1));self.assertEqual(next(iter(audit.values())),'policy_conditions_found')

    def test_detail_state_expires_on_outage(self):
        from radar.official_runtime import public_report
        rows=[{'id':x['id'],'name':x['name'],'role':x['role'],'state':'ok','rows':1,'review':0,'accepted':0} for x in manifest()['services']]
        x=self.row()
        report={'results':rows,'candidates':[x],'checked_at':'2026-12-10T08:00:00+09:00','pending':[]}
        from radar.identity import canonical_url
        prev=public_report(report,checked=1,audit={canonical_url(x['url']):'closed'})
        self.assertEqual(prev['candidates'][0]['detail_status'],'closed')
        report['candidates']=[]
        next(r for r in rows if r['id']=='10')['state']='timeout'
        current=public_report(report,old=prev)
        self.assertNotIn('detail_status',current['candidates'][0])
        self.assertIn('이전 API',current['candidates'][0]['reason'])
