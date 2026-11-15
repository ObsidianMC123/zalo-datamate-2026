"""Tim cau train theo regex (tren cau da bo dau) + in dap an + ket qua v4: py -X utf8 tools\\train_grep.py "<regex>" [max]"""
import json, re, sys, pathlib
sys.path.insert(0, r'D:\workspacezalo\datamate')
from datamate_rule_planner import norm
T = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
qs = [json.loads(l) for l in open(T / 'questions.jsonl', encoding='utf-8') if l.strip()]
gold = {g['id']: g for g in (json.loads(l) for l in open(T / 'answers.jsonl', encoding='utf-8') if l.strip())}
v4 = {d['id']: d for d in (json.loads(l) for l in open(r'D:\workspacezalo\logs\v14_train.jsonl', encoding='utf-8') if l.strip())}
rx = re.compile(sys.argv[1]); m = int(sys.argv[2]) if len(sys.argv) > 2 else 40
n = 0; st = {}
for q in qs:
    if rx.search(norm(q['question'])):
        n += 1
        d = v4.get(q['id'], {})
        st[d.get('status')] = st.get(d.get('status'), 0) + 1
        if n <= m:
            g = gold[q['id']]
            print(q['id'], q['business_id'], q['as_of_date'], '|', q['question'])
            print('    GOLD', g.get('type'), json.dumps(g.get('answer'), ensure_ascii=False)[:150], '| v4', d.get('status'), d.get('kind'))
print('TOTAL', n, st)

