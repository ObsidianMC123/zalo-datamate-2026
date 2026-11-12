"""v7 (01/11/2026): so public_v6 vs public_v7: cau cu bi doi (phai = 0) + danh sach cau moi tra loi theo kind."""
import json, pathlib, sys, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
a = sys.argv[1] if len(sys.argv) > 1 else 'public_v6.jsonl'
b = sys.argv[2] if len(sys.argv) > 2 else 'public_v7.jsonl'
A = {json.loads(l)['id']: json.loads(l) for l in open(ROOT / 'submissions' / a, encoding='utf-8') if l.strip()}
B = {json.loads(l)['id']: json.loads(l) for l in open(ROOT / 'submissions' / b, encoding='utf-8') if l.strip()}
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
changed, new, dropped = [], [], []
for i, x in A.items():
    y = B[i]
    if x['type'] != 'abstain' and y['type'] == 'abstain':
        dropped.append(i)
    elif x['type'] != 'abstain' and (x['type'], x.get('answer')) != (y['type'], y.get('answer')):
        changed.append(i)
    elif x['type'] == 'abstain' and y['type'] != 'abstain':
        new.append(i)
print(f'{a} -> {b}: answered {sum(v["type"]!="abstain" for v in A.values())} -> {sum(v["type"]!="abstain" for v in B.values())}')
print('cau cu bi DOI dap an:', len(changed), changed[:10])
print('cau cu bi BO:', len(dropped), dropped[:10])
print('cau MOI tra loi:', len(new), dict(collections.Counter(ck[i]['kind'] for i in new)))
for i in sorted(new, key=lambda i: (ck[i]['kind'], ck[i]['business_id'])):
    c = ck[i]
    print(f"{c['kind']:18s} {c['business_id'][-2:]} {json.dumps(B[i].get('answer'), ensure_ascii=False)[:50]:50s} | {norm(c['question'])}")
