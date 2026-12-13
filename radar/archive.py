"""Incremental public catalog. Absence is not evidence of cancellation."""
from copy import deepcopy
import datetime as dt
from .identity import canonical_url, same_event, distinct_id
from .eligibility import item_restriction

TRACK=('title','start','deadline','eligibility','prize','description','category','region','verified','ai_evidence','application_evidence','scope','online','korean_eligibility','eligibility_evidence','online_evidence','deadline_original','deadline_at','start_at','rules_url','start_precision','verification_method','reviewed_at','review_expires_at','notice_details','notice_attachments','prize_total','evidence_origin')
TERMINAL={'cancelled','closed_explicit','restricted'}
def status_at(row,today,asof=None):
    if row.get('status') in TERMINAL:return row['status']
    if row.get('deadline_at') and asof:
        now=dt.datetime.fromisoformat(asof)
        if dt.datetime.fromisoformat(row['deadline_at'])<=now:return 'closed'
        if row.get('start_at') and dt.datetime.fromisoformat(row['start_at'])>now:return 'upcoming'
    if row['deadline']<today:return 'closed'
    if row['start']>today:return 'upcoming'
    return 'open'
def event(row,t,kind,changes=None):
    e={'at':t,'type':kind}
    if changes:e['changes']=changes
    row.setdefault('history',[]).append(e)
def sources_of(row):
    return row.get('source_urls') or [{'url':row['url'],'source':row['source'],'last_seen':row.get('last_seen') or row.get('first_seen'),'state':'legacy'}]
def source_map(row):
    return {canonical_url(s['url']):dict(s) for s in sources_of(row)}
def initialize(row,t,today,recovered=False):
    x=deepcopy(row)
    x.setdefault('first_seen',x.get('last_seen') or t)
    x.setdefault('last_seen',x['first_seen'])
    x.setdefault('source_urls',sources_of(x))
    x.setdefault('alias_ids',[])
    x.setdefault('history',[])
    x.setdefault('freshness','unconfirmed')
    old_status=x.get('status')
    x['status']=status_at(x,today,t)
    if old_status and old_status!=x['status']:event(x,t,'status_changed',{'from':old_status,'to':x['status']})
    if recovered:event(x,t,'recovered',{'origin':'phase01 backup'})
    return x
def merge_aliases(base,row):
    aliases=set(base.get('alias_ids',[]))|set(row.get('alias_ids',[]))
    if row['id']!=base['id']:aliases.add(row['id'])
    aliases.discard(base['id'])
    base['alias_ids']=sorted(aliases)
def combine_sources(base,row):
    sm=source_map(base)
    for k,s in source_map(row).items():
        if k not in sm or (s.get('last_seen') or '')>(sm[k].get('last_seen') or ''):sm[k]=s
    base['source_urls']=list(sm.values())
def locate(rows,x):
    if x['id'] in rows and same_event(rows[x['id']],x):return x['id']
    return next((k for k,v in rows.items() if same_event(v,x)),None)
def ingest_previous(rows,row,t,today,recovered=False):
    x=initialize(row,t,today,recovered)
    k=locate(rows,x)
    if k is None:
        if x['id'] in rows:x['id']=distinct_id(x,rows)
        rows[x['id']]=x
        return
    base=rows[k];merge_aliases(base,x);combine_sources(base,x)
    base['first_seen']=min(base['first_seen'],x['first_seen'])
    base['last_seen']=max(base['last_seen'],x['last_seen'])
    # Preserve the secondary record's history rather than only its ID.
    for h in x.get('history',[]):
        if h not in base['history']:base['history'].append(h)
    if x['id']!=base['id']:event(base,t,'merged_alias',{'id':x['id']})
    base['history'].sort(key=lambda h:h['at'])
    if recovered:event(base,t,'recovered_alias',{'id':x['id']})
def reconcile(previous,recovery,found,observations,t,today):
    rows={}
    # Prefer IDs from current catalog; never replace them on a rename or cross-post.
    for x in previous:
        ingest_previous(rows,x,t,today)
    old_ids=set(rows)
    for x in recovery:
        if x['id'] in old_ids or any(x['id'] in r.get('alias_ids',[]) for r in rows.values()):continue
        ingest_previous(rows,x,t,today,True)
    restored=len(set(rows)-old_ids)
    baseline=set(rows)
    seen=set();primary_seen=set();conflicts=set()
    # Exact source match gets precedence over cross-posts; all source observations are retained.
    for raw in found:
        x=deepcopy(raw)
        k=locate(rows,x)
        if k is None:
            if x['id'] in rows:x['id']=distinct_id(x,rows)
            k=x['id'];base=initialize(x,t,today)
            event(base,t,'discovered')
            rows[k]=base
        else:
            base=rows[k]
            merge_aliases(base,x)
        sm=source_map(base);key=canonical_url(x['url'])
        prev_src=sm.get(key,{})
        sm[key]={**prev_src,'url':x['url'],'source':x['source'],'last_seen':t,'last_checked':t,'state':'confirmed','start':x['start'],'deadline':x['deadline']}
        base['source_urls']=list(sm.values())
        from .ybm_notice import can_promote
        if canonical_url(base['url'])!=key and can_promote(base,x):
            event(base,t,'primary_source_promoted',{'from':base['url'],'to':x['url']})
            base['url']=x['url'];base['source']=x['source'];conflicts.discard(k)
        # Prefer primary source data, or the first confirmed source if the primary was absent.
        primary=canonical_url(base['url'])==key
        if not primary and (x['start']!=base['start'] or x['deadline']!=base['deadline']):
            conflicts.add(k)
        if primary:primary_seen.add(k)
        if primary or (k not in seen and k not in conflicts and base.get('status') not in TERMINAL):
            changes={}
            # Never pair a new interval or eligibility with old provenance.
            changed_evidence=any(x.get(f)!=base.get(f) for f in ('title','start','deadline','eligibility'))
            if changed_evidence and not x.get('evidence_origin') and base.get('evidence_origin'):
                changes['evidence_origin']={'from':base.pop('evidence_origin'),'to':None}
                for f in ('ai_evidence','application_evidence'):
                    if not x.get(f) and base.get(f):
                        changes[f]={'from':base.pop(f),'to':None}
            for field in TRACK:
                val=x.get(field)
                if field in ('notice_details','notice_attachments','prize_total','deadline_at') and base.get('scope')!='global' and field=='deadline_at' and not primary:continue
                if val in (None,'') and base.get(field) not in (None,''):
                    # Explicit domestic cutoffs or totals must not survive a current primary notice that no longer supports them.
                    if primary and (field=='prize_total' or (field=='deadline_at' and base.get('scope')!='global')) and 'notice_details' in x:
                        changes[field]={'from':base.pop(field),'to':None}
                    continue
                if val!=base.get(field):
                    changes[field]={'from':base.get(field),'to':val}
                    base[field]=val
            if changes:event(base,t,'updated',changes)
        base['last_seen']=t
        base['freshness']='confirmed'
        if primary:base['last_verified_at']=t
        if base.get('status') not in TERMINAL or primary:
            if base.get('status') in TERMINAL:event(base,t,'reopened',{'from':base['status']})
            base['status']='open'
        seen.add(k)
    for k,base in rows.items():
        before=base.get('status')
        sm=source_map(base)
        primary=canonical_url(base['url'])
        decisive=None
        for key,src in sm.items():
            obs=observations.get(key)
            if not obs:continue
            src['last_checked']=t;src['state']=obs['state']
            if obs.get('http_status'):src['http_status']=obs['http_status']
            if obs.get('reason'):src['reason']=obs['reason']
            else:src.pop('reason',None)
            # Never infer withdrawal from a missing page, parser failure or list absence.
            if key==primary and obs['state'] in TERMINAL:decisive=obs['state']
        base['source_urls']=list(sm.values())
        if decisive:
            base['status']=decisive
            base['freshness']='confirmed'
            base['last_seen']=t
        elif k not in seen:
            base['freshness']='unconfirmed'
        elif any(s.get('state')=='confirmed' and s.get('last_checked')==t and s.get('deadline') and (s['deadline']!=base['deadline'] or s.get('start')!=base['start']) for s in sm.values()):
            base['freshness']='conflict'
        elif k not in primary_seen:
            base['freshness']='unconfirmed'
        reason=item_restriction(base)
        if reason and base.get('status') not in TERMINAL and status_at(base,today,t) in ('open','upcoming'):
            base['status']='restricted';event(base,t,'eligibility_review',{'reason':reason})
        base['status']=status_at(base,today,t)
        if base['status']!=before:event(base,t,'status_changed',{'from':before,'to':base['status']})
    # A reused title ID must not alias a different live canonical record.
    claimed=set(rows)
    for base in rows.values():
        base['alias_ids']=[a for a in base.get('alias_ids',[]) if a not in claimed]
        claimed.update(base['alias_ids'])
    return sorted(rows.values(),key=lambda x:(x['deadline'],x['title'])),len(set(rows)-baseline),restored
