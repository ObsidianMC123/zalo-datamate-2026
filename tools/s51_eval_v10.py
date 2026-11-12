"""v10 (02/11/2026): do pipeline/imports.py (+ cac module v10) tren cau v9 dang abstain.
  py -X utf8 tools\\s51_eval_v10.py            -> train (co gold)
  py -X utf8 tools\\s51_eval_v10.py --public   -> public (cau public_v9 abstain)
"""
import argparse, collections, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, score, canon, fix_typos  # noqa
from v10 import build_v10  # noqa
ap = argparse.ArgumentParser(); ap.add_argument('--public', action='store_true'); ap.add_argument('--biz', default='')
a = ap.parse_args()
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
if a.public:
    split = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'); cache = ROOT / 'cache' / 'public_v4b'
    ab = {r['id'] for r in read_jsonl(ROOT / 'submissions' / 'public_v9.jsonl') if r['type'] == 'abstain'}
    gold = {}
else:
    split = pathlib.Path(r'C:\Users\PC\Downloads\train\train'); cache = ROOT / 'cache' / 'train_v4'
    ab = {r['id'] for r in read_jsonl(ROOT / 'logs' / 'v9_train.jsonl')
          if r['status'] == 'abstain' or not gate.get(r['kind'], {}).get('allowed')}
    gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')}
qs = [q for q in read_jsonl(split / 'questions.jsonl') if q['id'] in ab and (not a.biz or q['business_id'] in a.biz.split(','))]
by = collections.defaultdict(list)
for q in qs:
    by[q['business_id']].append(q)
stat = collections.defaultdict(collections.Counter); lines = []; out = {}
t0 = time.monotonic()
for biz, bq in sorted(by.items()):
    db = db_for(split, biz, cache)
    for q in bq:
        r = build_v10(q['question'], q['as_of_date'], db, canon, fix_typos)
        if not r:
            continue
        t, ans, k, det = r
        pred = {'id': q['id'], 'type': t, 'answer': ans}
        out[q['id']] = (pred, k)
        st = score(pred, gold[q['id']]) if gold else 'public'
        stat[k][st] += 1
        g = gold.get(q['id'], {})
        lines.append(f"{st:7s} {k:18s} {biz[-3:]} {q['as_of_date']} pred={json.dumps(ans, ensure_ascii=False)[:40]} gold={json.dumps(g.get('answer'), ensure_ascii=False)[:40]}({g.get('type')}) det={str(det)[:60]} | {q['question'][:110]}")
    db.close()
    print(f'# {biz} {time.monotonic() - t0:.0f}s', flush=True)
for k, c in sorted(stat.items()):
    print(f'{k:18s} {dict(c)}')
print('TOTAL', dict(sum(stat.values(), collections.Counter())))
for l in sorted(lines):
    if a.public or not l.startswith('correct'):
        print(l)
(ROOT / 'logs' / ('s51_v10_public_preds.json' if a.public else 's51_v10_train_preds.json')).write_text(
    json.dumps(out, ensure_ascii=False), encoding='utf-8')
