"""15/11/2026: do cau viet lai boi Qwen3-4B (Kaggle, llama.cpp) -> luat hien tai (v20) tren may (KHONG chay AI).
  py -X utf8 tools\\s131_eval_rewrite.py kaggle\\rewrite_out.jsonl
Chi tinh cau ma luat hien tai (cau goc) dang abstain/bi gate chan. Cau viet lai phai qua llm_guard + gate.
In bang dung/sai theo prompt (p1/p2) va theo kind; ghi logs\\s131_<prompt>_public_extra.jsonl (dang --extra cua predict.py).
"""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, predict_one, score  # noqa
from llm_rewrite import parse_output, llm_guard  # noqa

TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
SPL = {'train': (TR, ROOT / 'cache' / 'train_v14'), 'public': (PUB, ROOT / 'cache' / 'public_v14')}

recs = read_jsonl(sys.argv[1])
prompts = [p for p in ('p1', 'p2') if p in recs[0]]
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
ok = lambda pred, kind: pred.get('type') != 'abstain' and gate.get(kind, {}).get('allowed')
gold = {g['id']: g for g in read_jsonl(TR / 'answers.jsonl')}
qmap = {}
for s, (sp, _) in SPL.items():
    for q in read_jsonl(sp / 'questions.jsonl'):
        qmap[(s, q['id'])] = q

st = {p: collections.Counter() for p in prompts}
bykind = {p: collections.Counter() for p in prompts}
extra = {p: [] for p in prompts}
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
            for p in prompts:
                st[p][s + ':already-answered-by-rules'] += 1
            continue
        for p in prompts:
            new = parse_output(r.get(p))
            good, why = llm_guard(q['question'], new)
            if not good:
                st[p][s + ':guard-' + why] += 1
                continue
            pred, kind, info = predict_one(dict(q, question=new), db)
            if not ok(pred, kind):
                st[p][s + ':still-abstain'] += 1
                continue
            if s == 'train':
                res = score(pred, gold[q['id']])
                st[p]['train:' + res] += 1
                bykind[p][(kind, res)] += 1
                print(f"{p} TRAIN {res.upper():7} {kind} | {q['question']} -> {new} | pred={pred.get('answer')} gold={gold[q['id']].get('answer')}")
            else:
                st[p]['public:NEW'] += 1
                bykind[p][(kind, 'public')] += 1
                extra[p].append(pred)
                print(f"{p} PUBLIC NEW {kind} | {q['question']} -> {new} | pred={str(pred.get('answer'))[:80]}")
    db.close()
for p in prompts:
    print('=====', p, dict(sorted(st[p].items())))
    print('  by kind:', sorted(bykind[p].items(), key=lambda x: -x[1]))
    out = ROOT / 'logs' / f's131_{p}_public_extra.jsonl'
    out.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in extra[p]), encoding='utf-8')
    print('  wrote', out, len(extra[p]))
