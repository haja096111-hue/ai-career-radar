"""Phase 13 catalog quality: quarantine unrelated evidence, keep historical identities.
No inferred eligibility, no fuzzy automatic merging, no credentials or personal records.
"""
import re
from .config import AI
from .identity import normalize_title,canonical_url
from .archive import event
from .eligibility import item_restriction,conditional_reason
PROFILE=re.compile(r'졸업\s*논문|자기소개서|자소서|합격\s*후기|직무역량|공정\s*개선\s*역량')
HOLD_REASON='AI 활용 근거가 공고 본문이 아닌 경력·자기소개서 문구로 의심됨 — 원문 재검증 필요'
def apply_quality_holds(items,t):
    for x in items:
        if x.get('scope')=='global':continue
        evidence=x.get('ai_evidence') or ''
        contaminated=not AI.search(x['title']) and bool(PROFILE.search(evidence))
        if contaminated:
            if not x.get('quality_hold'):
                x['quality_hold']=HOLD_REASON
                event(x,t,'quality_hold',{'reason':HOLD_REASON})
            x['status']='restricted'
            x['freshness']='unconfirmed'
        elif x.get('quality_hold'):
            # Release only after primary-source fresh verification and actual AI evidence.
            if x.get('last_verified_at')==t and x.get('freshness')=='confirmed' and (AI.search(x['title']) or AI.search(evidence)) and not PROFILE.search(evidence):
                x.pop('quality_hold',None);event(x,t,'quality_released')
            else:
                x['status']='restricted';x['freshness']='unconfirmed'
        # Store the reason independently of lifecycle. A condition is not a
        # determination about any particular user's eligibility.
        details=x.get('notice_details') or {}
        condition=next((r for v in (x.get('eligibility',''),details.get('eligibility',{}).get('text',''),details.get('team',{}).get('text','')) if (r:=conditional_reason(v))), '')
        if condition:
            if x.get('eligibility_condition')!=condition:
                x['eligibility_condition']=condition
                event(x,t,'eligibility_condition',{'reason':condition})
            if x.get('status') in ('open','upcoming'):
                x['status']='restricted'
        elif x.get('eligibility_condition') and x.get('last_verified_at')==t and x.get('freshness')=='confirmed':
            x.pop('eligibility_condition',None)
            event(x,t,'eligibility_condition_cleared')
    return items
def identities(items):
    return {a for x in items for a in [x['id'],*x.get('alias_ids',[])]}
def audit_quality(items,previous=()):
    before,after=identities(previous),identities(items)
    if not before<=after:raise ValueError('catalog quality audit: historical ID loss')
    # Report counts only. Missing evidence is not the same as incorrect eligibility.
    return {'version':1,'records':len(items),'identity_count':len(after),
      'preserved_ids':len(before),'missing_ids':len(before-after),
      'alias_count':sum(len(x.get('alias_ids',[])) for x in items),
      'multi_source_count':sum(len({canonical_url(s['url']) for s in x.get('source_urls',[])})>1 for x in items),
      'quality_hold_count':sum(bool(x.get('quality_hold')) for x in items),
      'date_conflict_count':sum(x.get('freshness')=='conflict' for x in items),
      'missing_ai_evidence_count':sum(not x.get('ai_evidence') for x in items),
      'missing_application_evidence_count':sum(not x.get('application_evidence') for x in items),
      'eligibility_condition_count':sum(bool(x.get('eligibility_condition')) for x in items),
      'matched_notice_evidence_count':sum(bool(x.get('evidence_origin')) for x in items),
      'active_missing_evidence_count':sum(x.get('status') in ('open','upcoming') and not (x.get('ai_evidence') and x.get('application_evidence')) for x in items)}
