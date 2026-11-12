"""v11 (02/11/2026): chay module v11 (repair/phone/gp11) tren TAT CA cau cua cac biz chon.
  py -X utf8 tools\\s71_eval_v11.py --mod repair --split public --biz dev_012
  - train: so voi gold (correct/wrong) tren moi cau (ke ca cau v10 da tra loi)
  - public: so voi dap an public_v10 neu v10 da tra loi (khop/lech) -> kiem tra cheo; cau v10 abstain -> 'new'
Ghi logs\\s71_<mod>_<split>.txt va logs\\s71_<mod>_<split>_preds.json
"""
import argparse, collections, importlib, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, score, canon, fix_typos  # noqa
ap = argparse.ArgumentParser(); ap.add_argument('--mod', required=True); ap.add_argument('--split', default='public')
ap.add_argument('--biz', default=''); a = ap.parse_args()
mod = importlib.import_module(a.mod)
fn = getattr(mod, 'build_' + a.mod)
if a.split == 'public':
    split = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'); cache = ROOT / 'cache' / 'public_v4b'
    ref = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v10.jsonl')}; gold = {}
else:
    split = pathlib.Path(r'C:\Users\PC\Downloads\train\train'); cache = ROOT / 'cache' / 'train_v4'
    gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')}; ref = {}
qs = [q for q in read_jsonl(split / 'questions.jsonl') if not a.biz or q['business_id'] in a.biz.split(',')]
by = collections.defaultdict(list)
for q in qs:
    by[q['business_id']].append(q)
stat = collections.defaultdict(collections.Counter); lines = []; out = {}; t0 = time.monotonic()
for biz, bq in sorted(by.items()):
    db = db_for(split, biz, cache)
    for q in bq:
        try:
            r = fn(q['question'], q['as_of_date'], db, canon, fix_typos)
        except Exception as e:
            r = None; lines.append(f'EXC {q["id"]} {e!r} | {q["question"]}')
        if not r:
            continue
        t, ans, k, det = r
        pred = {'id': q['id'], 'type': t, 'answer': ans}
        out[q['id']] = (pred, k)
        if gold:
            st = score(pred, gold[q['id']]); g = gold[q['id']]
            gs = f"gold={json.dumps(g.get('answer'), ensure_ascii=False)[:60]}({g.get('type')})"
        else:
            rr = ref.get(q['id'], {})
            if rr.get('type', 'abstain') == 'abstain':
                st = 'new'
            else:
                st = 'agree' if score(pred, rr) == 'correct' else 'DIFF'
            gs = f"v10={json.dumps(rr.get('answer'), ensure_ascii=False)[:60]}"
        stat[k][st] += 1
        lines.append(f"{st:7s} {k:22s} {biz[-3:]} {q['id']} {q['as_of_date']} pred={json.dumps(ans, ensure_ascii=False)[:90]} {gs} det={str(det)[:70]} | {q['question']}")
    db.close()
    print(f'# {biz} {time.monotonic() - t0:.0f}s', flush=True)
rep = [f'{k:22s} {dict(c)}' for k, c in sorted(stat.items())]
rep.append('TOTAL ' + str(dict(sum(stat.values(), collections.Counter()))))
txt = '\n'.join(rep + sorted(lines))
(ROOT / 'logs' / f's71_{a.mod}_{a.split}.txt').write_text(txt, encoding='utf-8')
(ROOT / 'logs' / f's71_{a.mod}_{a.split}_preds.json').write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
print('\n'.join(rep))
