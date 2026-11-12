"""v7 (01/11/2026): do pipeline/extra.py tren cac cau TRAIN ma v6 abstain (khong chay lai ca bo 3000 cau).
  py -X utf8 tools\\s12_eval_extra.py [--public] [--show]
Bao cao theo kind: dung/sai, va liet ke cau sai. --public: liet ke cau public duoc tra loi them (khong co gold).
Cung do "typo-rerun": chay lai luat cu (_predict_strict) tren cau da sua loi go telex."""
import argparse, collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, db_for, score, _predict_strict, canon  # noqa
from extra import build_extra, fix_typos  # noqa
from datamate_rule_planner import norm  # noqa

ap = argparse.ArgumentParser()
ap.add_argument('--public', action='store_true')
ap.add_argument('--show', action='store_true')
a = ap.parse_args()

if a.public:
    split = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'); cache = ROOT / 'cache' / 'public_v4b'
    base = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v6.jsonl')}
    ab_ids = {i for i, r in base.items() if r['type'] == 'abstain'}
    gold = {}
else:
    split = pathlib.Path(r'C:\Users\PC\Downloads\train\train'); cache = ROOT / 'cache' / 'train_v4'
    v6 = read_jsonl(ROOT / 'logs' / 'v6_train.jsonl')
    ab_ids = {r['id'] for r in v6 if r['status'] == 'abstain'}
    gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')}
qs = [q for q in read_jsonl(split / 'questions.jsonl') if q['id'] in ab_ids]
bybiz = collections.defaultdict(list)
for q in qs:
    bybiz[q['business_id']].append(q)
stat = collections.defaultdict(collections.Counter)
lines = []
for biz, bq in sorted(bybiz.items()):
    db = db_for(split, biz, cache)
    for q in bq:
        s = fix_typos(canon(q['question']))
        r = build_extra(s, q['as_of_date'], db)
        if r:
            t, ans, kind, det = r
            pred = {'id': q['id'], 'type': t, 'answer': ans}
        else:
            if s == canon(q['question']):
                continue
            pred, kind, det = _predict_strict(dict(q, question=s), db)
            if pred.get('type') == 'abstain':
                continue
            kind = 'typo:' + kind
        st = score(pred, gold[q['id']]) if gold else 'public'
        stat[kind][st] += 1
        g = gold.get(q['id'], {})
        lines.append(f"{st:7s} {kind:20s} {biz[-3:]} pred={json.dumps(pred.get('answer'), ensure_ascii=False)[:70]} "
                     f"gold={json.dumps(g.get('answer'), ensure_ascii=False)[:60]}({g.get('type')}) det={str(det)[:30]} | {s}")
    db.close()
print('questions considered', len(qs))
for k, c in sorted(stat.items()):
    print(f"{k:24s} {dict(c)}")
tot = sum((c for c in stat.values()), collections.Counter())
print('TOTAL', dict(tot))
for l in sorted(lines):
    if a.show or a.public or not l.startswith('correct'):
        print(l)
