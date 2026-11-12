"""Cham luat price_change tren TOAN BO 3000 cau train (cau nao luat bat la tinh), so voi v4.
  py -X utf8 tools\\eval_price_change.py [--public]
"""
import collections as C, json, pathlib, sqlite3, sys
sys.path.insert(0, r'D:\workspacezalo\datamate'); sys.path.insert(0, r'D:\workspacezalo\pipeline')
from datamate_rule_planner import norm
from price_change import build_price_change
from common import score
PUB = '--public' in sys.argv
T = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test' if PUB else r'C:\Users\PC\Downloads\train\train')
CACHE = pathlib.Path(r'D:\workspacezalo\cache\public_v4b' if PUB else r'D:\workspacezalo\cache\train_v4')
qs = [json.loads(l) for l in open(T / 'questions.jsonl', encoding='utf-8') if l.strip()]
gold = {} if PUB else {g['id']: g for g in (json.loads(l) for l in open(T / 'answers.jsonl', encoding='utf-8') if l.strip())}
v4 = {}
if not PUB:
    v4 = {d['id']: d['status'] for d in (json.loads(l) for l in open(r'D:\workspacezalo\logs\v4_train.jsonl', encoding='utf-8') if l.strip())}
else:
    v4 = {json.loads(l)['id']: json.loads(l)['type'] for l in open(r'D:\workspacezalo\submissions\public_v4.jsonl', encoding='utf-8') if l.strip()}
dbs = {}
st = C.Counter(); why = C.Counter(); trans = C.Counter(); out = []
for q in qs:
    b = q['business_id']
    if b not in dbs:
        p = CACHE / f'{b}.sqlite'
        dbs[b] = sqlite3.connect(f'file:{p}?mode=ro', uri=True) if p.exists() else None
    db = dbs[b]
    if db is None:
        continue
    try:
        val, det = build_price_change(q['question'], q['as_of_date'], db, norm)
    except Exception as ex:
        val, det = None, 'pc-error:' + type(ex).__name__
    if det == 'pc-not-pattern':
        continue
    if val is None:
        why[det] += 1; continue
    pred = {'id': q['id'], 'type': 'percent', 'answer': val}
    if PUB:
        st['answered'] += 1; trans[f'v4 {v4.get(q["id"])} -> pc'] += 1
        out.append(f"{q['id']} {b} {val} | {det} | {q['question'][:90]}")
        continue
    s = score(pred, gold[q['id']])
    st[s] += 1; trans[f'v4 {v4.get(q["id"])} -> {s}'] += 1
    if s == 'wrong':
        out.append(f"WRONG {q['id']} {b} pred={val} gold={gold[q['id']].get('type')}:{gold[q['id']].get('answer')} | {det} | {q['question'][:90]}")
print('split', 'public' if PUB else 'train', dict(st))
print('abstain reasons', dict(why))
print('transitions', dict(trans))
for r in out[:40]:
    print(r)
