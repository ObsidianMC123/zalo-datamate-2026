"""02/11/2026 (v10 tham do): tom tat cau v9 dang abstain.
  py -X utf8 tools\\s46_abstain_v9.py  -> logs\\s46_*.txt
"""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl  # noqa

# ---- train
tr = read_jsonl(ROOT / 'logs' / 'v9_train.jsonl')
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
st = collections.Counter(); bykind = collections.Counter(); wrong = collections.Counter()
out = []
for r in tr:
    s = r['status']
    if s != 'abstain' and not gate.get(r['kind'], {}).get('allowed'):
        s = 'gated-' + s
    st[s] += 1
    if s == 'wrong':
        wrong[r['kind']] += 1
    if s.startswith('abstain') or s.startswith('gated'):
        bykind[(r['kind'], r['gold']['type'], s)] += 1
        out.append(f"{r['kind']:24s} {s:14s} {r['gold']['type']:12s} {r['business_id'][-3:]} {json.dumps(r['gold'].get('answer'), ensure_ascii=False)[:50]:50s} | {r['question'][:140]}")
with open(ROOT / 'logs' / 's46_train_abstain.txt', 'w', encoding='utf-8') as f:
    f.write(f"status {dict(st)}\nwrong by kind {dict(wrong.most_common())}\n")
    for k, c in bykind.most_common():
        f.write(f"{c:5d} {k}\n")
    f.write('\n'.join(sorted(out)))
print('train', dict(st))
print('train wrong', dict(wrong.most_common(12)))
print('train abstain top:')
for k, c in bykind.most_common(30):
    print(f"  {c:4d} {k}")

# ---- public
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v9.jsonl')}
pk = collections.Counter(); pb = collections.Counter(); out = []
for qid, c in ck.items():
    if sub[qid]['type'] != 'abstain':
        continue
    pk[c['kind']] += 1; pb[c['business_id']] += 1
    out.append(f"{c['kind']:24s} {c['business_id'][-3:]} {str(c['info'])[:30]:30s} | {c['question'][:150]}")
with open(ROOT / 'logs' / 's46_public_abstain.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(sorted(out)))
print('public abstain', sum(pk.values()))
print('  by kind', dict(pk.most_common(25)))
print('  by biz', dict(sorted(pb.items())))
