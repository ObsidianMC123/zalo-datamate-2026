"""13/11/2026: do pipeline/v15.py doc lap: chay tren MOI cau train (co gold) + cau public v13c dang abstain.
  py -X utf8 tools\\s109_eval_v15.py > logs\\s109_eval_v15.txt
"""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, db_for, canon, score  # noqa
from v15 import build_v15  # noqa

TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
gold = {g['id']: g for g in read_jsonl(TR / 'answers.jsonl')}
v12 = {r['id']: r for r in read_jsonl(ROOT / 'logs' / 'v12_train.jsonl')}
st = collections.defaultdict(collections.Counter)
print('=== TRAIN ===')
dbs = {}
for q in read_jsonl(TR / 'questions.jsonl'):
    b = q['business_id']
    if b not in dbs:
        dbs[b] = db_for(TR, b, ROOT / 'cache' / 'train_v12')
    try:
        r = build_v15(q['question'], q['as_of_date'], dbs[b], canon)
    except Exception as ex:
        print('ERR', q['id'], repr(ex)); continue
    if not r:
        continue
    t, ans, k, det = r
    s = score({'id': q['id'], 'type': t, 'answer': ans}, gold[q['id']])
    st[k][s] += 1
    old = v12.get(q['id'], {}).get('status')
    print(f"  {k} {s:7s} (v12 {old}) {q['id']} {b} -> {ans} gold={gold[q['id']].get('answer')} det={det} | {q['question']}")
for k, c in st.items():
    print(k, dict(c))
print('\n=== PUBLIC (v13c abstain) ===')
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v13c.jsonl')}
dbs = {}
newc = collections.Counter()
for q in read_jsonl(PUB / 'questions.jsonl'):
    b = q['business_id']
    if b not in dbs:
        dbs[b] = db_for(PUB, b, ROOT / 'cache' / 'public_v12')
    try:
        r = build_v15(q['question'], q['as_of_date'], dbs[b], canon)
    except Exception as ex:
        print('ERR', q['id'], repr(ex)); continue
    if not r:
        continue
    t, ans, k, det = r
    flag = 'NEW' if sub[q['id']]['type'] == 'abstain' else f"had {sub[q['id']].get('answer')}"
    if flag == 'NEW':
        newc[k] += 1
    print(f"  {k} {flag} {q['id']} {b[-3:]} -> {t}:{ans} det={det} | {q['question']}")
print('public moi:', dict(newc), 'tong', sum(newc.values()))
