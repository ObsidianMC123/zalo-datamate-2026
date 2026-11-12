"""So public_v5 vs public_v6: cau moi tra loi (theo kind) + cau v5 bi doi. Khong co dap an public."""
import json, pathlib, collections as C, sys
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'pipeline'))
from canon import canon  # noqa
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
A = {json.loads(l)['id']: json.loads(l) for l in open(ROOT / 'submissions' / 'public_v5.jsonl', encoding='utf-8') if l.strip()}
B = {json.loads(l)['id']: json.loads(l) for l in open(ROOT / 'submissions' / 'public_v6.jsonl', encoding='utf-8') if l.strip()}
new, changed = [], 0
for i, b in B.items():
    a = A[i]
    if a['type'] == 'abstain' and b['type'] != 'abstain':
        new.append(i)
    elif a != b:
        changed += 1
print('v5 tra loi', sum(p['type'] != 'abstain' for p in A.values()), '| v6 tra loi', sum(p['type'] != 'abstain' for p in B.values()),
      '| moi', len(new), '| cau v5 bi doi', changed)
print('moi theo kind:', dict(C.Counter(ck[i]['kind'] for i in new).most_common()))
for i in sorted(new, key=lambda x: ck[x]['kind']):
    c = ck[i]
    print(f"- [{c['kind']}] {c['business_id']} | {c['question']}\n    => {json.dumps(B[i].get('answer'), ensure_ascii=False)[:70]} ({B[i]['type']}) | {str(c['info'])[:90]}")
