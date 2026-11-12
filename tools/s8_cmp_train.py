"""So 2 file cham train (mac dinh v5 vs v6): cau doi trang thai, theo kind, in cau SAI moi.
  py -X utf8 tools\\s8_cmp_train.py [old] [new]
"""
import json, pathlib, sys, collections as C
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'pipeline'))
from canon import canon  # noqa
old = sys.argv[1] if len(sys.argv) > 1 else 'logs/v5_train.jsonl'
new = sys.argv[2] if len(sys.argv) > 2 else 'logs/v6_train.jsonl'
A = {json.loads(l)['id']: json.loads(l) for l in open(ROOT / old, encoding='utf-8') if l.strip()}
B = {json.loads(l)['id']: json.loads(l) for l in open(ROOT / new, encoding='utf-8') if l.strip()}
tr = C.Counter(); byk = C.defaultdict(C.Counter)
for i, b in B.items():
    a = A[i]
    if a['status'] != b['status']:
        tr[(a['status'], b['status'])] += 1
        byk[b['kind']][b['status']] += 1
print('chuyen trang thai:', dict(tr))
for k, c in sorted(byk.items(), key=lambda x: -sum(x[1].values())):
    print(f'  {k:32} {dict(c)}')
print('\n=== cau MOI tra loi SAI ===')
for i, b in B.items():
    a = A[i]
    if a['status'] == 'abstain' and b['status'] == 'wrong':
        print(f"- [{b['kind']}] {b['question']}\n    canon: {canon(b['question'])}\n    pred={json.dumps(b['pred'].get('answer'), ensure_ascii=False)[:60]} {b['pred']['type']} | gold={json.dumps(b['gold'].get('answer'), ensure_ascii=False)[:60]} {b['gold']['type']}\n    info={str(b['info'])[:160]}")
print('\n=== cau cu dung/sai bi doi ===')
for i, b in B.items():
    a = A[i]
    if a['status'] != 'abstain' and a['status'] != b['status']:
        print('  ', a['status'], '->', b['status'], b['question'])
