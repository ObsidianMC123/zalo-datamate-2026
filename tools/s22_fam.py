"""v8 (02/11/2026): tim cau train theo regex (cau bo dau) + gold + trang thai v7 (kind/info).
  py -X utf8 tools\\s22_fam.py "<regex>" [max] [log=logs\\v7_train.jsonl]
"""
import json, re, sys, pathlib, collections
sys.path.insert(0, r'D:\workspacezalo\datamate')
from datamate_rule_planner import norm
T = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
qs = [json.loads(l) for l in open(T / 'questions.jsonl', encoding='utf-8') if l.strip()]
gold = {g['id']: g for g in (json.loads(l) for l in open(T / 'answers.jsonl', encoding='utf-8') if l.strip())}
log = sys.argv[3] if len(sys.argv) > 3 else r'D:\workspacezalo\logs\v7_train.jsonl'
v = {d['id']: d for d in (json.loads(l) for l in open(log, encoding='utf-8') if l.strip())}
rx = re.compile(sys.argv[1]); m = int(sys.argv[2]) if len(sys.argv) > 2 else 40
n = 0; st = collections.Counter()
for q in qs:
    s = norm(q['question'])
    if not rx.search(s):
        continue
    n += 1
    d = v.get(q['id'], {})
    st[d.get('status')] += 1
    if n <= m:
        g = gold[q['id']]
        print(q['id'], q['business_id'], q['as_of_date'], '|', s)
        print('    GOLD', g.get('type'), json.dumps(g.get('answer'), ensure_ascii=False)[:120], '| v7', d.get('status'),
              d.get('kind'), str(d.get('info') or d.get('detail') or '')[:60], '| pred', json.dumps(d.get('pred') or d.get('answer'), ensure_ascii=False)[:80])
print('TOTAL', n, dict(st))
