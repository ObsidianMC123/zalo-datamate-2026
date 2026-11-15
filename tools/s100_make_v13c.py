"""12/11/2026 v13c = public_v13b + cau doi gia PC2 (datamate\\price_change.py TRIGGER "len <so>" + strict_guard bo luat
tho/ly do cho price-change-qty-pct). Lay dap an bang predict_one that (code hien tai), chi them cau v13b dang abstain.
Train: logs\\s97_pc2_eval.txt (+1 dung, 0 sai moi). Public: +3.
  py -X utf8 tools\\s100_make_v13c.py
"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for, read_jsonl, predict_one  # noqa
from datamate_rule_planner import norm  # noqa
import price_change  # noqa
SPLIT = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
gate = json.loads((ROOT / 'config' / 'gate_v13b.json').read_text(encoding='utf-8'))['kinds']
base = [json.loads(l) for l in open(ROOT / 'submissions' / 'public_v13b.jsonl', encoding='utf-8') if l.strip()]
qs = {q['id']: q for q in read_jsonl(SPLIT / 'questions.jsonl')}
dbs, add, out = {}, [], []
for r in base:
    q = qs[r['id']]
    if r['type'] == 'abstain' and price_change.TRIGGER.search(norm(q['question'])):
        b = q['business_id']
        dbs.setdefault(b, db_for(SPLIT, b, ROOT / 'cache' / 'public_v12'))
        p, k, info = predict_one(q, dbs[b])
        if p.get('type') != 'abstain' and gate.get(k, {}).get('allowed'):
            r = {x: p[x] for x in ('id', 'type', 'answer')}; add.append((k, r, q['question']))
    out.append(r)
assert len(out) == 1000 and len({r['id'] for r in out}) == 1000
with open(ROOT / 'submissions' / 'public_v13c.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
for a in add:
    print(a)
print('public_v13c answered', sum(r['type'] != 'abstain' for r in out), '/', len(out), '| them', len(add))
