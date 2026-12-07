import copy,unittest,datetime as dt
from xml.etree import ElementTree as E
from radar.alerts import build,rss
from test_collector import sample
class AlertTests(unittest.TestCase):
    def pair(self):
        old=sample();new=copy.deepcopy(old);new['updated']='2026-12-04T09:00:00+09:00'
        return old,new
    def test_new_and_changes(self):
        old,new=self.pair();new['items'][0]['deadline']='2026-12-21'
        new['items'].append(dict(new['items'][0],id='new',title='새 대회',url='https://example.org/new'))
        events=build(old,new)['events']
        self.assertEqual({e['kind'] for e in events},{'new','changed'})
        self.assertIn('마감일',next(e['detail'] for e in events if e['kind']=='changed'))
    def test_alias_not_new(self):
        old,new=self.pair();new['items'][0].update(id='canonical',alias_ids=['fixture'])
        self.assertFalse(any(e['kind']=='new' for e in build(old,new)['events']))
    def test_deadline_dedup_and_exact_cutoff(self):
        old,new=self.pair();new['items'][0].update(deadline='2026-12-04',status='open',freshness='confirmed',deadline_at='2026-12-04T10:00:00+09:00')
        a=build(old,new);later=copy.deepcopy(new);later['updated']='2026-12-04T09:30:00+09:00'
        b=build(new,later,a);self.assertEqual(sum(e['kind']=='deadline' for e in b['events']),1)
        later['updated']='2026-12-04T11:00:00+09:00'
        self.assertFalse(any(e['kind']=='deadline' for e in build(new,later)['events']))
    def test_unconfirmed_no_deadline(self):
        old,new=self.pair();new['items'][0].update(deadline='2026-12-05',status='open',freshness='unconfirmed')
        self.assertFalse(any(e['kind']=='deadline' for e in build(old,new)['events']))
    def test_outage_and_recovery(self):
        old,new=self.pair();new['results'][0].update(ok=False,count=0,status='failed')
        a=build(old,new);self.assertEqual(a['health']['extracted'],0);self.assertEqual({e['kind'] for e in a['events']},{'source','health'})
        restored=copy.deepcopy(old);restored['updated']='2026-12-05T09:00:00+09:00'
        self.assertTrue(any('접근 복구' in e['detail'] for e in build(new,restored)['events']))
    def test_xml_and_private_fields(self):
        old,new=self.pair();new['items'][0].update(title='AI < & 대회',note='SECRET',project={'receipt':'PRIVATE'})
        new['items'][0]['deadline']='2026-12-21'
        a=build(old,new);out=rss(a);self.assertNotIn(b'SECRET',out);self.assertNotIn(b'PRIVATE',out)
        root=E.fromstring(out);self.assertEqual(root.find('./channel/item/title').text,'AI < & 대회')
    def test_retention(self):
        old,new=self.pair();new['items'][0]['deadline']='2026-12-21';a=build(old,new)
        late=copy.deepcopy(new);late['updated']='2027-01-05T09:00:00+09:00'
        self.assertEqual(build(new,late,a)['events'],[])
class WatchdogTests(unittest.TestCase):
    def test_current_and_stale(self):
        from radar.watchdog import assess
        d=sample();f={'updated':d['updated'],'health':{'configured':1,'accessible':1}}
        self.assertEqual(assess(d,f,dt.datetime.fromisoformat('2026-12-03T13:00:00+09:00')),[])
        self.assertTrue(assess(d,f,dt.datetime.fromisoformat('2026-12-06T13:00:00+09:00')))
        f['health']['accessible']=0
        self.assertIn('all sources inaccessible',assess(d,f,dt.datetime.fromisoformat('2026-12-03T13:00:00+09:00')))
if __name__=='__main__':unittest.main()
