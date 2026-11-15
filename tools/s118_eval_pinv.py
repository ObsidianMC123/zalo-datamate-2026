"""13/11/2026 v16: do tac dong sua strict_guard product-inventory ("ton" khop "tong"/"boston").
Chon cau ma luat cu khop ma luat moi KHONG khop -> chay predict_one (code moi) + gate -> so voi gold (train) / v15 (public).
  py -X utf8 tools\\s118_eval_pinv.py > logs\\s118_eval_pinv.txt
"""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, predict_one, score  # noqa
from strict_guard import fold, has  # noqa

TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']


def affected(q):
    f = fold(q)
    return has(f, 'nhap', 'tru ', 'con lai', 'ton') and not re.search(r'\b(?:nhap|tru|con lai|ton)\b', f)


def run(split, cache, ref, is_train):
    gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')} if is_train else {}
    qs = [q for q in read_jsonl(split / 'questions.jsonl') if affected(q['question'])]
    print(f'=== {split.name}: {len(qs)} cau bi anh huong ===')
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
                print(f"  {o}->{s} {kind} {q['id']} {b} pred={pred.get('answer')} gold={gold[q['id']].get('answer')} | {q['question']}")
            else:
                oa = old.get('answer') if old.get('type') != 'abstain' else 'ABSTAIN'
                na = pred.get('answer') if pred.get('type') != 'abstain' else 'ABSTAIN'
                tag = 'same' if oa == na else ('NEW' if oa == 'ABSTAIN' else ('DROP' if na == 'ABSTAIN' else 'CHG'))
                st[tag] += 1
                out[q['id']] = pred
                print(f"  {tag} {kind} {q['id']} {b[-3:]} old={oa} new={na} | {q['question']}")
        db.close()
    print(dict(st))
    return out


tr_ref = {r['id']: r for r in read_jsonl(ROOT / 'logs' / 'v14_train.jsonl')}
run(TR, ROOT / 'cache' / 'train_v14', tr_ref, True)
pub_ref = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v15.jsonl')}
out = run(PUB, ROOT / 'cache' / 'public_v14', pub_ref, False)
json.dump(out, open(ROOT / 'logs' / 's118_pinv_public.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('[DONE-MARKER]')
