"""v9 (02/11/2026): do nhanh pipeline/extra3.py tren cau v8 dang abstain.
  py -X utf8 tools\\s37_eval_v9.py            -> train (co gold)
  py -X utf8 tools\\s37_eval_v9.py --public   -> public (so voi submissions\\public_v8.jsonl)
"""
import argparse, collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, score, canon, fix_typos  # noqa
from extra3 import build_v9  # noqa
ap = argparse.ArgumentParser(); ap.add_argument('--public', action='store_true'); a = ap.parse_args()
if a.public:
    split = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'); cache = ROOT / 'cache' / 'public_v4b'
    ab = {r['id'] for r in read_jsonl(ROOT / 'submissions' / 'public_v8.jsonl') if r['type'] == 'abstain'}
    gold = {}
else:
    split = pathlib.Path(r'C:\Users\PC\Downloads\train\train'); cache = ROOT / 'cache' / 'train_v4'
    v8 = read_jsonl(ROOT / 'logs' / 'v8_train.jsonl')
    ab = {r['id'] for r in v8 if r['status'] == 'abstain'}
    gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')}
qs = [q for q in read_jsonl(split / 'questions.jsonl') if q['id'] in ab]
by = collections.defaultdict(list)
for q in qs:
    by[q['business_id']].append(q)
stat = collections.defaultdict(collections.Counter); lines = []; out = {}
for biz, bq in sorted(by.items()):
    db = db_for(split, biz, cache)
    for q in bq:
        r = build_v9(q['question'], q['as_of_date'], db, canon, fix_typos)
        if not r:
            continue
        t, ans, k, det = r
        pred = {'id': q['id'], 'type': t, 'answer': ans}
        out[q['id']] = (pred, k)
        st = score(pred, gold[q['id']]) if gold else 'public'
        stat[k][st] += 1
        g = gold.get(q['id'], {})
        lines.append(f"{st:7s} {k:14s} {biz[-3:]} {q['as_of_date']} pred={json.dumps(ans, ensure_ascii=False)[:40]} gold={json.dumps(g.get('answer'), ensure_ascii=False)[:40]}({g.get('type')}) det={det[:50]} | {q['question'][:120]}")
    db.close()
for k, c in sorted(stat.items()):
    print(f'{k:16s} {dict(c)}')
print('TOTAL', dict(sum(stat.values(), collections.Counter())))
for l in sorted(lines):
    print(l)
if a.public:
    (ROOT / 'logs' / 's37_v9_public_preds.json').write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
