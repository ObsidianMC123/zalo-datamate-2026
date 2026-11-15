"""12/11/2026 v13 PC2: cau MOI khop TRIGGER doi gia (len <so>) ma TRIGGER cu khong khop -> chay predict_one that,
so voi v12 (train: cham voi gold; public: so voi checkpoint v12).
  py -X utf8 tools\\s97_pc2_eval.py  -> logs\\s97_pc2_eval.txt
"""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for, read_jsonl, predict_one, score  # noqa
from datamate_rule_planner import norm  # noqa
import price_change  # noqa
OLD = re.compile(r'\b(len gia|tang gia|doi gia|giam gia|ha gia|xuong gia)\b')
NEW = price_change.TRIGGER
out = []
V12 = {r['id']: r['status'] for r in read_jsonl(ROOT / 'logs' / 'v12_train.jsonl')}


def run(split, cache, gold, prev):
    qs = read_jsonl(split / 'questions.jsonl'); dbs = {}; st = collections.Counter()
    for q in qs:
        s = norm(q['question'])
        if not (OLD.search(s) or NEW.search(s)):
            continue
        b = q['business_id']
        if b not in dbs:
            dbs[b] = db_for(split, b, cache)
        p, k, info = predict_one(q, dbs[b])
        old = prev.get(q['id'])
        if gold:
            res = score(p, gold[q['id']]) + '<-' + str(V12.get(q['id']))
        else:
            res = 'same' if old == p.get('answer') else 'CHANGED'
        st[(k, res)] += 1
        out.append(f"{split.name:12s} {b} {k:22s} {res:8s} new={p.get('answer')} old={old} gold={(gold or {}).get(q['id'], {}).get('answer')} | {q['question']}")
    return st


TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
G = {g['id']: g for g in read_jsonl(TR / 'answers.jsonl')}
st_tr = run(TR, ROOT / 'cache' / 'train_v12', G, {})
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint_v12.json').read_text(encoding='utf-8'))
PREV = {i: c['pred'].get('answer') for i, c in ck.items()}
st_pu = run(pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'), ROOT / 'cache' / 'public_v12', None, PREV)
txt = 'TRAIN ' + str(dict(st_tr)) + '\nPUBLIC ' + str(dict(st_pu)) + '\n' + '\n'.join(out)
(ROOT / 'logs' / 's97_pc2_eval.txt').write_text(txt, encoding='utf-8')
print(txt)
