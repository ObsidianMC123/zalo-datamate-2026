"""13/11/2026: in cac cau train cua 1 so kind (v14_train.jsonl) kem pred/gold de soi vi sao sai.
  py -X utf8 tools\\s115_kind_train.py kind1,kind2 [logs\\v14_train.jsonl]
"""
import json, pathlib, sys, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
kinds = set(sys.argv[1].split(','))
path = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'logs' / 'v14_train.jsonl'
rows = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
if len(sys.argv) > 3 and sys.argv[3] == 'keys':
    print(list(rows[0].keys())); print(rows[0]); sys.exit()
ct = collections.Counter()
for r in rows:
    k = r.get('kind')
    if k not in kinds:
        continue
    ct[(k, r.get('status') or r.get('result'))] += 1
    print(json.dumps({x: r.get(x) for x in r if x not in ('detail',)}, ensure_ascii=False)[:700])
print(ct)
