"""13/11/2026 v16: thu vien do tac dong 1 thay doi tren tap cau bi anh huong (dung chung cho s119+).
main(affected_fn, out_json): train (cache train_v14, so voi logs/v14_train.jsonl + gold) va public
(cache public_v14, so voi submissions/public_v15.jsonl). Ap gate config/gate.json nhu predict.py.
"""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, predict_one, score  # noqa

TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')


def run(split, cache, ref, is_train, affected, gate):
    gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')} if is_train else {}
    qs = [q for q in read_jsonl(split / 'questions.jsonl') if affected(q['question'])]
    print(f'=== {split.name}: {len(qs)} cau bi anh huong ===', flush=True)
    by = collections.defaultdict(list)
    for q in qs:
        by[q['business_id']].append(q)
    st = collections.Counter(); out = {}
    for b, bq in by.items():
        db = db_for(split, b, cache)
        for q in bq:
            pred, kind, info = predict_one(q, db)
            if pred.get('type') != 'abstain' and not gate.get(kind, {}).get('allowed'):
                pred = {'id': q['id'], 'type': 'abstain'}
            old = ref.get(q['id'], {})
            if is_train:
                s = score(pred, gold[q['id']]); o = old.get('status')
                st[(o, s)] += 1
                print(f"  {o}->{s} {kind} {q['id']} {b} pred={pred.get('answer')} gold={gold[q['id']].get('answer')} info={str(info)[:60]} | {q['question']}", flush=True)
            else:
                oa = old.get('answer') if old.get('type') != 'abstain' else 'ABSTAIN'
                na = pred.get('answer') if pred.get('type') != 'abstain' else 'ABSTAIN'
                tag = 'same' if oa == na else ('NEW' if oa == 'ABSTAIN' else ('DROP' if na == 'ABSTAIN' else 'CHG'))
                st[tag] += 1
                out[q['id']] = pred
                print(f"  {tag} {kind} {q['id']} {b[-3:]} old={oa} new={na} | {q['question']}", flush=True)
        db.close()
    print(dict(st), flush=True)
    return out


def main(affected, out_json, do_train=True, do_public=True, open_kinds=()):
    gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
    for k in open_kinds:  # thu mo gate cho kind nay (chi trong lan do)
        gate[k] = dict(gate.get(k, {}), allowed=True)
    if do_train:
        tr_ref = {r['id']: r for r in read_jsonl(ROOT / 'logs' / 'v14_train.jsonl')}
        run(TR, ROOT / 'cache' / 'train_v14', tr_ref, True, affected, gate)
    if do_public:
        pub_ref = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v15.jsonl')}
        out = run(PUB, ROOT / 'cache' / 'public_v14', pub_ref, False, affected, gate)
        json.dump(out, open(ROOT / 'logs' / out_json, 'w', encoding='utf-8'), ensure_ascii=False)
    print('[DONE-MARKER]', flush=True)
