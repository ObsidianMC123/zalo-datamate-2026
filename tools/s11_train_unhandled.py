"""Viec 5 (02/11): cau TRAIN ma v6 abstain (unhandled + cac kind khac), kem gold, de tim nhom lon nhat co the lam.
py -X utf8 tools\\s11_train_unhandled.py [logs\\v6_train.jsonl] > logs\\s11_train_unhandled.txt"""
import json, sys, collections, pathlib
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
p = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / 'logs' / 'v6_train.jsonl')
rows = [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
ab = [r for r in rows if r['status'] == 'abstain']
print('TOTAL', len(rows), 'abstain', len(ab))
print(collections.Counter(r['kind'] for r in ab).most_common(40))
for r in sorted(ab, key=lambda r: (r['kind'] or '', r['business_id'])):
    if r['kind'] != 'unhandled':
        continue
    g = r['gold']
    ans = json.dumps(g.get('answer'), ensure_ascii=False)[:80]
    print(f"{r['business_id'][-3:]}|{g.get('type')}|{ans}|{norm(r['question'])}")
