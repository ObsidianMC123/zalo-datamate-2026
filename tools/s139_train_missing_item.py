"""15/11/2026: train - cau hoi doanh thu/so luong 1 mon ma luat abstain vi 'revenue-of-item'/'unclear-revenue':
gold la gi (0? unanswerable? so)? Mon do co trong DB khong?
  py -X utf8 tools\\s139_train_missing_item.py
"""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, norm  # noqa
TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
gold = {g['id']: g for g in read_jsonl(TR / 'answers.jsonl')}
qs = {q['id']: q for q in read_jsonl(TR / 'questions.jsonl')}
print('gold types:', collections.Counter(g['type'] for g in gold.values()))
ex = [g for g in gold.values() if g['type'] == 'unanswerable'][:3]
for g in ex:
    print('UNANS', qs[g['id']]['question'], '|', json.dumps(g, ensure_ascii=False)[:300])
ck = json.loads((ROOT / 'logs' / 'v16_train.jsonl').read_text(encoding='utf-8').splitlines()[0]) if (ROOT / 'logs' / 'v16_train.jsonl').exists() else None
print('v16_train first row keys:', list(ck.keys()) if ck else None)
rows = [json.loads(l) for l in open(ROOT / 'logs' / 'v16_train.jsonl', encoding='utf-8') if l.strip()]
c = collections.Counter()
for r in rows:
    info = str(r.get('info', ''))
    if 'revenue-of-item' in info or 'unclear-revenue' in info:
        g = gold.get(r['id'], {})
        c[(info[:40], g.get('type'), g.get('answer') == 0)] += 1
        if c[(info[:40], g.get('type'), g.get('answer') == 0)] <= 3:
            print('ITEM', info[:40], '|', qs[r['id']]['question'], '| gold', json.dumps(g, ensure_ascii=False)[:160])
for k, v in c.most_common():
    print(v, k)
