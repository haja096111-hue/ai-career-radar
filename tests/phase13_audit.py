"""Read-only real production snapshot replay, Phase 13."""
import json
from pathlib import Path
from radar.archive import reconcile
from radar.data_quality import apply_quality_holds,audit_quality
from radar.parser import now
from radar.schema import validate_dataset
p=Path('site/data.json');raw=p.read_bytes();d=json.loads(raw);t=now().isoformat(timespec='seconds')
rows,_,_=reconcile(d['items'],[],[],{},t,t[:10]);apply_quality_holds(rows,t)
validate_dataset(dict(d,items=rows))
q=audit_quality(rows,d['items'])
assert p.read_bytes()==raw
print('Phase 13 snapshot replay:',json.dumps({'before':len(d['items']),'after':len(rows),**q}),flush=True)
Path('phase13-audit.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
