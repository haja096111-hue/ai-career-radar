"""Read-only live integration: collect to temp path and verify historical identity preservation."""
import json,shutil,tempfile
from pathlib import Path
from radar.pipeline import main
from radar.schema import validate_dataset
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'site/data.json'
recovery=ROOT/'radar/recovery/phase01.json'
before=source.read_bytes()
old=json.loads(before)
back=json.loads(recovery.read_text(encoding='utf-8'))
with tempfile.TemporaryDirectory() as td:
    target=Path(td)/'data.json'
    shutil.copyfile(source,target)
    main(target,recovery)
    new=json.loads(target.read_text(encoding='utf-8'))
    validate_dataset(new)
    expected={x['id'] for x in old['items']+back['items']}
    represented={a for x in new['items'] for a in [x['id'],*x['alias_ids']]}
    assert expected<=represented, f'missing historical IDs: {expected-represented}'
    assert source.read_bytes()==before,'production snapshot was altered by test'
    assert any(x.get('ok') and x['count']>0 for x in new['results']),'no live notice successfully parsed'
    print(f'Live integration PASS: {len(expected)} historical IDs preserved; {len(new["items"])} unique records; {new["restored"]} restored')
    for r in new['results']:print(r['name'],r['status'],r['count'],r['error'])
    (ROOT/'live-check.json').write_text(json.dumps(new,ensure_ascii=False,indent=2),encoding='utf-8')
