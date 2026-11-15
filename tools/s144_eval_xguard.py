"""15/11/2026: do buoc AI (cau viet lai Qwen3-4B tu Kaggle) + luat v22 + cross_guard (loc TU DONG thay loc tay v21).
  py -X utf8 tools\\s144_eval_xguard.py kaggle\\rewrite_out.jsonl [p1|p2]
In: train dung/sai, public cau moi (giu / bo + ly do), so voi 8 cau v21 loc tay.
"""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, predict_one, score  # noqa
from llm_rewrite import parse_output, llm_guard, cross_guard  # noqa

TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
SPL = {'train': (TR, ROOT / 'cache' / 'train_v14'), 'public': (PUB, ROOT / 'cache' / 'public_v14')}
V21 = {'q_0ed1ebc4fe4d', 'q_4f77d67fdf9c', 'q_bf314c953c1e', 'q_83107c3303b5',
       'q_41a1d3818421', 'q_4c8fda6cf0df', 'q_8103cddd9040', 'q_7e5199bfe720'}
recs = read_jsonl(sys.argv[1])
P = sys.argv[2] if len(sys.argv) > 2 else 'p1'
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
ok = lambda pred, kind: pred.get('type') != 'abstain' and gate.get(kind, {}).get('allowed')
gold = {g['id']: g for g in read_jsonl(TR / 'answers.jsonl')}
qmap = {}
for s, (sp, _) in SPL.items():
    for q in read_jsonl(sp / 'questions.jsonl'):
        qmap[(s, q['id'])] = q
st = collections.Counter()
kept = []
by = collections.defaultdict(list)
for r in recs:
    by[(r['split'], r['business_id'])].append(r)
for (s, b), rs in sorted(by.items()):
    sp, cache = SPL[s]
    db = db_for(sp, b, cache)
    for r in rs:
        q = qmap[(s, r['id'])]
        p0, k0, _ = predict_one(q, db)
        if ok(p0, k0):
            st[s + ':answered-by-rules'] += 1
            continue
        new = parse_output(r.get(P))
        good, why = llm_guard(q['question'], new)
        if not good:
            st[s + ':guard-' + why] += 1
            continue
        pred, kind, info = predict_one(dict(q, question=new), db)
        if not ok(pred, kind):
            st[s + ':still-abstain'] += 1
            continue
        xg = cross_guard(q['question'], kind, db)
        if s == 'train':
            res = score(pred, gold[q['id']])
            st[f'train:{"DROP" if xg else "KEEP"}:{res}'] += 1
            print(f'TRAIN {"DROP " + xg if xg else "KEEP"} {res.upper()} {kind} | {q["question"]} -> {new}')
        else:
            st[f'public:{"DROP" if xg else "KEEP"}'] += 1
            tag = 'v21' if q['id'] in V21 else '---'
            st[f'public:{"DROP" if xg else "KEEP"}:{tag}'] += 1
            print(f'PUBLIC {"DROP " + xg if xg else "KEEP"} [{tag}] {kind} | {q["question"]} -> {new} | {str(pred.get("answer"))[:50]}')
            if not xg:
                kept.append(dict(pred, id=q['id']))
    db.close()
print('=====', P, dict(sorted(st.items())))
out = ROOT / 'logs' / f's144_{P}_public_extra.jsonl'
out.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in kept), encoding='utf-8')
print('wrote', out, len(kept))
