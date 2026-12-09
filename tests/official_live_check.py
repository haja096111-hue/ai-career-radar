"""Run real API candidate verification and reconciliation without modifying production."""
import json
from pathlib import Path
from radar.official_runtime import validate_report,verify_candidates,public_report
from radar.official_collect import dryrun
from radar.parser import now
root=Path(__file__).resolve().parents[1]
path=root/'official-api-preflight.json'
report=validate_report(json.loads(path.read_text(encoding='utf-8')))
detail_audit={}
verified,_,checked=verify_candidates(report,now().date().isoformat(),audit=detail_audit)
audit=dryrun(verified)
assert audit['missing_ids']==0
public=public_report(report,verified=verified,checked=checked,audit=detail_audit)
assert public['verified_count']==len(verified)
assert all(x['status']=='review' for x in public['candidates'])
result={'detail_checked':checked,'verified_count':len(verified),'review_count':len(public['candidates']),'catalog_audit':audit,'outcomes':public['verification_outcomes']}
print('API runtime live gate:',json.dumps(result),flush=True)
report['runtime_check']=result
path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
