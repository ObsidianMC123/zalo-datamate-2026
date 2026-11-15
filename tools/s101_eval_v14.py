"""12/11/2026: do pipeline/v14.py tren TOAN BO train (moi cau, ke ca cau da tra loi) + liet ke cau public v13c abstain ma v14 tra loi.
  py -X utf8 tools\\s101_eval_v14.py > logs\\s101_eval_v14.txt
"""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, db_for, canon, score  # noqa
from v14 import build_v14  # noqa

TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
PU = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
gold = {r['id']: r for r in read_jsonl(TR / 'answers.jsonl')}
st = collections.defaultdict(collections.Counter)
bad = []
dbs = {}
for q in read_jsonl(TR / 'questions.jsonl'):
    b = q['business_id']
    if b not in dbs:
        dbs[b] = db_for(TR, b, ROOT / 'cache' / 'train_v12')
    try:
        r = build_v14(q['question'], q['as_of_date'], dbs[b], canon)
    except Exception as ex:
        print('ERR', q['id'], repr(ex)); continue
    if not r:
        continue
    t, a, k, det = r
    g = gold[q['id']]
    sc = score({'type': t, 'answer': a}, g)
    st[k][sc] += 1
    if sc != 'correct':
        bad.append(f"  {sc} {k} {q['id']} pred={a} gold={g.get('type')}:{g.get('answer')} det={det} | {q['question']}")
print('=== TRAIN ===')
for k, c in st.items():
    print(k, dict(c))
print('\n'.join(bad))
for d in dbs.values():
    d.close()

print('\n=== PUBLIC (v13c abstain) ===')
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v13c.jsonl')}
dbs = {}
newc = collections.Counter()
for q in read_jsonl(PU / 'questions.jsonl'):
    if sub[q['id']]['type'] != 'abstain':
        continue
    b = q['business_id']
    if b not in dbs:
        dbs[b] = db_for(PU, b, ROOT / 'cache' / 'public_v12')
    try:
        r = build_v14(q['question'], q['as_of_date'], dbs[b], canon)
    except Exception as ex:
        print('ERR', q['id'], repr(ex)); continue
    if r:
        newc[r[2]] += 1
        print(f"  {r[2]} {q['id']} {b[-3:]} -> {r[0]}:{r[1]} det={r[3]} | {q['question']}")
print('public moi:', dict(newc), 'tong', sum(newc.values()))
