"""PA train SAU KHI ap gate.json (eval_biz.py cham KHONG qua gate -> diem train bi thoi phong vi cac kind bi gate).
  py -X utf8 tools\\s17_gated_train_pa.py logs\\v7_train.jsonl [config\\gate.json]"""
import json, sys, collections, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
p = sys.argv[1]
g = json.loads(pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
c = collections.Counter(); blocked = collections.Counter()
for d in map(json.loads, open(p, encoding='utf-8')):
    st = d['status']
    if st != 'abstain' and not g.get(d['kind'], {}).get('allowed'):
        blocked[(d['kind'], st)] += 1
        st = 'abstain'
    c[st] += 1
n = sum(c.values())
print(p, dict(c), 'PA(gated) %+.4f' % ((c['correct'] - c['wrong']) / n))
print('bi gate chan:', dict(blocked))
