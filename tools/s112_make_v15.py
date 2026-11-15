"""13/11/2026: public_v15.jsonl = public_v14.jsonl + pipeline/v15.py cho cau v14 con abstain
(giong predict_one: v15 chi chay khi v10/v11/v14 khong tra loi). DB = cache\\public_v14 (cung DB voi v14).
  py -X utf8 tools\\s112_make_v15.py
"""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, write_jsonl, db_for, canon  # noqa
from v15 import build_v15  # noqa

PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
gate = json.loads((ROOT / 'config' / 'gate_v15.json').read_text(encoding='utf-8'))['kinds']
v14 = read_jsonl(ROOT / 'submissions' / 'public_v14.jsonl')
qs = {q['id']: q for q in read_jsonl(PUB / 'questions.jsonl')}
assert len(v14) == 1000
dbs, out, add = {}, [], collections.Counter()
for r in v14:
    q = qs[r['id']]
    if r['type'] == 'abstain':
        b = q['business_id']
        if b not in dbs:
            dbs[b] = db_for(PUB, b, ROOT / 'cache' / 'public_v14')
        res = build_v15(q['question'], q['as_of_date'], dbs[b], canon)
        if res and gate.get(res[2], {}).get('allowed'):
            t, ans, k, det = res
            r = {'id': r['id'], 'type': t, 'answer': ans}
            add[k] += 1
            print(f"  {k} {q['id']} {b[-3:]} -> {ans} det={det} | {q['question']}")
    out.append(r)
assert len(out) == 1000 and len({r['id'] for r in out}) == 1000
write_jsonl(ROOT / 'submissions' / 'public_v15.jsonl', out)
print('them', dict(add), 'tong', sum(add.values()), '| answered', sum(r['type'] != 'abstain' for r in out), '/ 1000')
