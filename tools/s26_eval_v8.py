"""v8 (02/11/2026): do nhanh pipeline/extra2.py.
  TRAIN : chay predict_one (v8) tren cau v7 abstain + kiem health_veto tren cau v7 da tra loi.
  PUBLIC (--public): liet ke cau public duoc tra loi them / bi health bo (so voi submissions\\public_v7.jsonl).
  py -X utf8 tools\\s26_eval_v8.py [--public] [--show]
"""
import argparse, collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, db_for, score, predict_one, health_veto, _GATED_V6  # noqa
from datamate_rule_planner import norm  # noqa

ap = argparse.ArgumentParser()
ap.add_argument('--public', action='store_true')
ap.add_argument('--show', action='store_true')
a = ap.parse_args()
if a.public:
    split = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'); cache = ROOT / 'cache' / 'public_v4b'
    base = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v7.jsonl')}
    ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
    kind_of = {i: c.get('kind') for i, c in ck.items()}
    answered = {i for i, r in base.items() if r['type'] != 'abstain'}
    gold = {}
else:
    split = pathlib.Path(r'C:\Users\PC\Downloads\train\train'); cache = ROOT / 'cache' / 'train_v4'
    v7 = read_jsonl(ROOT / 'logs' / 'v7_train.jsonl')
    kind_of = {r['id']: r['kind'] for r in v7}
    answered = {r['id'] for r in v7 if r['status'] != 'abstain' and r['kind'] not in _GATED_V6}
    st7 = {r['id']: r['status'] for r in v7}
    gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')}
qs = read_jsonl(split / 'questions.jsonl')
bybiz = collections.defaultdict(list)
for q in qs:
    bybiz[q['business_id']].append(q)
stat = collections.defaultdict(collections.Counter)
veto = collections.Counter()
lines = []
for biz, bq in sorted(bybiz.items()):
    db = db_for(split, biz, cache)
    for q in bq:
        if q['id'] in answered:
            why = health_veto(db, kind_of.get(q['id']))
            if why:
                k = (kind_of.get(q['id']), why, st7.get(q['id']) if not a.public else 'public')
                veto[k] += 1
                lines.append(f"HEALTH  {k} {biz} | {norm(q['question'])}")
            continue
        pred, kind, info = predict_one(q, db)
        if pred.get('type') == 'abstain' or not (str(info).startswith(('y|', 'dialect|'))):
            continue
        tag = kind if str(info).startswith('y|') else 'dialect:' + kind
        st = score(pred, gold[q['id']]) if gold else 'public'
        stat[tag][st] += 1
        g = gold.get(q['id'], {})
        lines.append(f"{st:7s} {tag:24s} {biz[-3:]} pred={json.dumps(pred.get('answer'), ensure_ascii=False)[:60]} "
                     f"gold={json.dumps(g.get('answer'), ensure_ascii=False)[:50]}({g.get('type')}) det={str(info)[:40]} | {norm(q['question'])}")
    db.close()
for k, c in sorted(stat.items()):
    print(f"{k:28s} {dict(c)}")
print('TOTAL new', dict(sum((c for c in stat.values()), collections.Counter())))
print('HEALTH veto (kind, why, v7 status):', dict(veto))
for l in sorted(lines):
    if a.show or a.public or not l.startswith('correct'):
        print(l)
