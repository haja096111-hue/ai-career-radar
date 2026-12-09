"""Version 1 compatibility schema and atomic JSON persistence."""
import datetime as dt
import json, os, tempfile
from pathlib import Path
from urllib.parse import urlsplit

def date(value, field):
    if not isinstance(value,str):
        raise ValueError(field+' must be an ISO date')
    try:
        result=dt.date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(field+' invalid date') from exc
    if result.isoformat()!=value:
        raise ValueError(field+' must use YYYY-MM-DD')
    return result

def http_url(value, field):
    if not isinstance(value,str):
        raise ValueError(field+' invalid URL')
    p=urlsplit(value)
    if p.scheme not in ('http','https') or not p.hostname or p.username or p.password:
        raise ValueError(field+' invalid URL')

def validate_dataset(data):
    if not isinstance(data,dict):
        raise ValueError('dataset must be an object')
    for k in ('items','sources','results'):
        if not isinstance(data.get(k),list):
            raise ValueError(k+' must be an array')
    ids=set()
    for item in data['items']:
        if not isinstance(item,dict):
            raise ValueError('item must be an object')
        for k in ('id','title','source','url','start','deadline','category','eligibility','region'):
            if not isinstance(item.get(k),str) or not item[k].strip():
                raise ValueError('missing/invalid '+k)
        if item['id'] in ids:
            raise ValueError('duplicate id '+item['id'])
        ids.add(item['id'])
        if type(item.get('verified')) is not bool:
            raise ValueError('verified must be boolean')
        if date(item['start'],'start')>date(item['deadline'],'deadline'):
            raise ValueError('start after deadline')
        http_url(item['url'],'item.url')
        if 'eligibility_condition' in item and (not isinstance(item['eligibility_condition'],str) or not item['eligibility_condition'].strip()):raise ValueError('invalid eligibility condition')
        if item.get('evidence_origin') is not None:
            e=item['evidence_origin']
            if not isinstance(e,dict) or e.get('method')!='matched_notice':raise ValueError('invalid evidence provenance')
            http_url(e.get('url'),'evidence origin')
            if not all(isinstance(item.get(k),str) and item[k].strip() for k in ('ai_evidence','application_evidence')):raise ValueError('missing evidence with provenance')
        if 'notice_details' in item:
            from .details import LABELS
            details=item['notice_details']
            if not isinstance(details,dict):raise ValueError('invalid notice details')
            for key,field in details.items():
                if key not in LABELS or not isinstance(field,dict):raise ValueError('invalid notice field')
                if not all(isinstance(field.get(k),str) and field[k].strip() for k in ('text','label')):raise ValueError('missing detail evidence')
                if len(field['text'])>600 or len(field['label'])>120:raise ValueError('oversized detail evidence')
                http_url(field.get('url'),'notice_details.url')
        if item.get('scope')!='global' and item.get('deadline_at'):
            b=dt.datetime.fromisoformat(item['deadline_at'])
            if b.utcoffset()!=dt.timedelta(hours=9) or b.date().isoformat()!=item['deadline']:raise ValueError('domestic cutoff inconsistent with date')
        if 'prize_total' in item and item['prize_total'] is not None:
            p=item['prize_total']
            if not isinstance(p,dict) or p.get('currency') not in ('KRW','USD') or type(p.get('amount')) not in (int,float) or not 0<p['amount']<1e12 or not isinstance(p.get('evidence'),str) or not p['evidence']:raise ValueError('invalid total prize evidence')
            http_url(p.get('url'),'prize_total.url')
        if 'notice_attachments' in item and item['notice_attachments'] is not None:
            files=item['notice_attachments']
            if not isinstance(files,list) or len(files)>10:raise ValueError('invalid attachments')
            for f in files:
                if not isinstance(f,dict) or f.get('state')!='not_parsed' or not isinstance(f.get('title'),str) or not f['title']:raise ValueError('invalid attachment')
                http_url(f.get('url'),'attachment.url')
        if item.get('scope')=='global':
            if item.get('online') is not True or item.get('korean_eligibility')!='supported_by_rules':raise ValueError('global eligibility not validated')
            for k in ('eligibility_evidence','online_evidence','deadline_original','ai_evidence','application_evidence'):
                if not isinstance(item.get(k),str) or not item[k].strip():raise ValueError('missing global evidence '+k)
            http_url(item.get('rules_url'),'rules_url')
            if item.get('verification_method')=='manual':
                checked=date(item.get('reviewed_at'),'reviewed_at')
                expires=dt.datetime.fromisoformat(item['review_expires_at'])
                if expires.utcoffset()!=dt.timedelta(hours=9) or not 0<(expires.date()-checked).days<=3:raise ValueError('invalid manual review validity')
            b=dt.datetime.fromisoformat(item['deadline_at'])
            a=dt.datetime.fromisoformat(item['start_at']) if item.get('start_at') else None
            if not a and item.get('start_precision')!='date':raise ValueError('missing global start precision')
            if b.utcoffset()!=dt.timedelta(hours=9) or b.date().isoformat()!=item['deadline'] or (a and (a.utcoffset()!=dt.timedelta(hours=9) or a>=b or a.date().isoformat()!=item['start'])):
                raise ValueError('global timestamps must be consistent KST instants')
    for row in data.get('global_reviews',[]):
        if row.get('status')!='review' or not all(isinstance(row.get(k),str) and row[k].strip() for k in ('title','source','reason')):
            raise ValueError('invalid global review candidate')
        http_url(row.get('url'),'review.url')
    if data.get('schema_version') not in (None,1,2):raise ValueError('unsupported schema version')
    if data.get('schema_version')==2:
        aliases=set()
        for item in data['items']:
            if item.get('status') not in ('open','upcoming','closed','cancelled','closed_explicit','restricted'):raise ValueError('invalid lifecycle status')
            if item.get('freshness') not in ('confirmed','unconfirmed','conflict'):raise ValueError('invalid freshness')
            for k in ('history','source_urls','alias_ids'):
                if not isinstance(item.get(k),list):raise ValueError('invalid '+k)
            for a in item['alias_ids']:
                if not isinstance(a,str) or a in ids or a in aliases:raise ValueError('conflicting alias ID')
                aliases.add(a)
            for src in item['source_urls']:
                if not isinstance(src,dict) or not isinstance(src.get('source'),str):raise ValueError('invalid source observation')
                http_url(src.get('url'),'observation.url')
            for h in item['history']:
                if not isinstance(h,dict) or not isinstance(h.get('type'),str) or not isinstance(h.get('at'),str):raise ValueError('invalid history event')
    for s in data['sources']:
        if not isinstance(s,dict) or not isinstance(s.get('name'),str):
            raise ValueError('invalid source')
        http_url(s.get('url'),'source.url')
    for r in data['results']:
        if not isinstance(r,dict) or not isinstance(r.get('name'),str) or type(r.get('ok')) is not bool or type(r.get('count')) is not int or r['count']<0:
            raise ValueError('invalid source result')
    if type(data.get('added')) is not int or data['added']<0:
        raise ValueError('invalid added')
    for k in ('updated','last_success'):
        if data.get(k) is not None:
            if not isinstance(data[k],str) or dt.datetime.fromisoformat(data[k]).tzinfo is None:
                raise ValueError(k+' must have timezone')
    return data

def atomic_write(path,data):
    validate_dataset(data)
    path=Path(path)
    fd,tmp=tempfile.mkstemp(prefix='.radar-',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(data,f,ensure_ascii=False,indent=2)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
