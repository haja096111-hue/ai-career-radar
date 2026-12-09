"""Normalized, lossless SQLite audit index built from the public JSON snapshot.
JSON remains the browser contract. The DB is a release audit artifact, not a new server.
No reference API response is fabricated into a qualification or opportunity.
"""
import argparse,json,sqlite3,tempfile,os
from pathlib import Path
from .schema import validate_dataset
from .identity import canonical_url
from .data_quality import identities

def packed(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))
DDL="""
PRAGMA foreign_keys=ON;
CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE notices(id TEXT PRIMARY KEY,title TEXT NOT NULL,category TEXT NOT NULL,status TEXT NOT NULL,start TEXT NOT NULL,deadline TEXT NOT NULL,scope TEXT NOT NULL,record_json TEXT NOT NULL);
CREATE TABLE identities(id TEXT PRIMARY KEY,notice_id TEXT NOT NULL REFERENCES notices(id),is_alias INTEGER NOT NULL CHECK(is_alias IN (0,1)));
CREATE TABLE source_pages(id INTEGER PRIMARY KEY,url TEXT NOT NULL UNIQUE);
CREATE TABLE observations(notice_id TEXT NOT NULL REFERENCES notices(id),page_id INTEGER NOT NULL REFERENCES source_pages(id),ordinal INTEGER NOT NULL,source TEXT NOT NULL,state TEXT,checked_at TEXT,payload TEXT NOT NULL,PRIMARY KEY(notice_id,ordinal));
CREATE TABLE evidence(notice_id TEXT NOT NULL REFERENCES notices(id),field TEXT NOT NULL,text TEXT NOT NULL,url TEXT,method TEXT NOT NULL,PRIMARY KEY(notice_id,field));
CREATE TABLE history(notice_id TEXT NOT NULL REFERENCES notices(id),ordinal INTEGER NOT NULL,at TEXT NOT NULL,event_type TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(notice_id,ordinal));
CREATE TABLE organization_mentions(notice_id TEXT NOT NULL REFERENCES notices(id),role TEXT NOT NULL,name TEXT NOT NULL,url TEXT NOT NULL,PRIMARY KEY(notice_id,role));
CREATE TABLE api_status(id TEXT PRIMARY KEY,name TEXT NOT NULL,state TEXT NOT NULL,rows INTEGER NOT NULL,role TEXT NOT NULL);
CREATE TABLE api_review_candidates(ordinal INTEGER PRIMARY KEY,source_id TEXT NOT NULL REFERENCES api_status(id),title TEXT NOT NULL,url TEXT NOT NULL,payload TEXT NOT NULL);
CREATE VIEW contests AS SELECT * FROM notices WHERE category NOT IN ('자격증','지원사업');
CREATE VIEW qualifications AS SELECT * FROM notices WHERE category='자격증';
CREATE VIEW grants AS SELECT * FROM notices WHERE category='지원사업';
CREATE INDEX notice_status_deadline ON notices(status,deadline);
CREATE INDEX identity_notice ON identities(notice_id);
"""
def build(data,path):
    validate_dataset(data)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.catalog-',suffix='.sqlite3');os.close(fd)
    try:
        with sqlite3.connect(tmp) as c:
            c.executescript(DDL)
            c.executemany('INSERT INTO metadata VALUES (?,?)',[('schema','1'),('updated',data.get('updated') or ''),('snapshot_sha256',__import__('hashlib').sha256(packed(data).encode()).hexdigest())])
            for x in data['items']:
                i=x['id']
                c.execute('INSERT INTO notices VALUES (?,?,?,?,?,?,?,?)',(i,x['title'],x['category'],x.get('status','unknown'),x['start'],x['deadline'],x.get('scope','domestic'),packed(x)))
                c.executemany('INSERT INTO identities VALUES (?,?,?)',[(i,i,0)]+[(a,i,1) for a in x.get('alias_ids',[])])
                for n,s in enumerate(x.get('source_urls') or [{'url':x['url'],'source':x['source'] }]):
                    u=canonical_url(s['url'])
                    c.execute('INSERT OR IGNORE INTO source_pages(url) VALUES (?)',(u,))
                    pid=c.execute('SELECT id FROM source_pages WHERE url=?',(u,)).fetchone()[0]
                    c.execute('INSERT INTO observations VALUES (?,?,?,?,?,?,?)',(i,pid,n,s['source'],s.get('state'),s.get('last_checked'),packed(s)))
                origin=x.get('evidence_origin') or {}
                for key in ('ai_evidence','application_evidence','eligibility_evidence','online_evidence'):
                    if x.get(key):
                        method=origin.get('method','legacy_unattributed') if key in ('ai_evidence','application_evidence') else 'rules_evidence'
                        u=origin.get('url') if key in ('ai_evidence','application_evidence') else x.get('rules_url')
                        if x.get('quality_hold') and key=='ai_evidence':method='quality_hold';u=None
                        c.execute('INSERT INTO evidence VALUES (?,?,?,?,?)',(i,key,x[key],u,method))
                for key,v in (x.get('notice_details') or {}).items():
                    c.execute('INSERT INTO evidence VALUES (?,?,?,?,?)',(i,'detail:'+key,v['text'],v['url'],'labelled_detail'))
                    if key in ('organizer','operator'):
                        c.execute('INSERT INTO organization_mentions VALUES (?,?,?,?)',(i,key,v['text'],v['url']))
                for n,h in enumerate(x.get('history',[])):
                    c.execute('INSERT INTO history VALUES (?,?,?,?,?)',(i,n,h['at'],h['type'],packed(h)))
            official=data.get('official_apis') or {}
            for x in official.get('results',[]):
                c.execute('INSERT INTO api_status VALUES (?,?,?,?,?)',(x['id'],x['name'],x['state'],x['rows'],x['role']))
            for n,x in enumerate(official.get('candidates',[])):
                c.execute('INSERT INTO api_review_candidates VALUES (?,?,?,?,?)',(n,x['id'],x['title'],x['url'],packed(x)))
            c.commit()
            report=verify(c,data)
        os.replace(tmp,path)
        return report
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def verify(c,data):
    if c.execute('PRAGMA integrity_check').fetchall()!=[('ok',)] or c.execute('PRAGMA foreign_key_check').fetchall():raise ValueError('SQLite integrity failure')
    actual={r[0] for r in c.execute('SELECT id FROM identities')}
    if actual!=identities(data['items']):raise ValueError('SQLite historical ID mismatch')
    recovered={r[0]:json.loads(r[1]) for r in c.execute('SELECT id,record_json FROM notices')}
    if recovered!={x['id']:x for x in data['items']}:raise ValueError('SQLite lossless snapshot mismatch')
    for x in data['items']:
        i=x['id']
        if [json.loads(r[0]) for r in c.execute('SELECT payload FROM history WHERE notice_id=? ORDER BY ordinal',(i,))]!=x.get('history',[]):raise ValueError('SQLite history mismatch')
        if x.get('source_urls') and [json.loads(r[0]) for r in c.execute('SELECT payload FROM observations WHERE notice_id=? ORDER BY ordinal',(i,))]!=x['source_urls']:raise ValueError('SQLite observation mismatch')
    tables=('notices','identities','source_pages','observations','evidence','history','organization_mentions','api_status','api_review_candidates','contests','qualifications','grants')
    return {**{t:c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in tables},'integrity':'ok','foreign_keys':'ok','lossless':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('snapshot');p.add_argument('output');a=p.parse_args()
    d=json.loads(Path(a.snapshot).read_text(encoding='utf-8'))
    print('Normalized catalog DB PASS:',packed(build(d,a.output)),flush=True)
