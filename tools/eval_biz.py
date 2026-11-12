"""Cham nhanh 1 vai doanh nghiep train voi cache rieng (khong dung toi logs/ chinh).
  py -X utf8 tools\\eval_biz.py biz_117,biz_123 [--cache cache\\train_dev] [--rebuild] [--out logs\\dev_eval.jsonl]
"""
import argparse, collections, json, pathlib, shutil, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, db_for, predict_one, score  # noqa

ap = argparse.ArgumentParser()
ap.add_argument('biz')
ap.add_argument('--split', default=r'C:\Users\PC\Downloads\train\train')
ap.add_argument('--cache', default=str(ROOT / 'cache' / 'train_dev'))
ap.add_argument('--rebuild', action='store_true')
ap.add_argument('--out', default=str(ROOT / 'logs' / 'dev_eval.jsonl'))
a = ap.parse_args()
split = pathlib.Path(a.split)
qs = read_jsonl(split / 'questions.jsonl')
gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')}
want = set(a.biz.split(',')) if a.biz != 'all' else {q['business_id'] for q in qs}
cache = pathlib.Path(a.cache)
det = []
tot = collections.Counter()
for biz in sorted(want):
    if a.rebuild:
        p = cache / f'{biz}.sqlite'
        if p.exists():
            p.unlink()
    db = db_for(split, biz, cache)
    c = collections.Counter()
    for q in qs:
        if q['business_id'] != biz:
            continue
        pred, kind, info = predict_one(q, db)
        st = score(pred, gold[q['id']])
        c[st] += 1
        det.append({'business_id': biz, 'id': q['id'], 'kind': kind, 'status': st, 'question': q['question'],
                    'pred': pred, 'gold': gold[q['id']], 'info': info})
    db.close()
    tot += c
    n = sum(c.values())
    print(f"{biz}: n={n} correct={c['correct']} wrong={c['wrong']} abstain={c['abstain']} PA={(c['correct']-c['wrong'])/n:+.4f}", flush=True)
n = sum(tot.values())
print(f"TOTAL n={n} correct={tot['correct']} wrong={tot['wrong']} abstain={tot['abstain']} PA={(tot['correct']-tot['wrong'])/max(n,1):+.4f}")
with open(a.out, 'w', encoding='utf-8') as f:
    for d in det:
        f.write(json.dumps(d, ensure_ascii=False, default=str) + '\n')
