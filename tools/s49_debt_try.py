"""02/11/2026 v10: thu bo chan deny-stock cho cau no (total-debt-snapshot...). Train co gold."""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
import common  # noqa
from common import read_jsonl, db_for, score  # noqa
DEBT = {'total-debt-snapshot', 'debt-repayment', 'top-customer-debt-snapshot'}
_ig = common.intent_guard
def ig(q, kind):
    w = _ig(q, kind)
    if w == 'deny-stock' and kind in DEBT:
        return None
    return w
common.intent_guard = ig
pub = '--public' in sys.argv
if pub:
    split = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'); cache = ROOT / 'cache' / 'public_v4b'
    ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
    sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v9.jsonl')}
    want = {k for k, c in ck.items() if sub[k]['type'] == 'abstain' and c['info'] == 'deny-stock'}
    gold = {}
else:
    split = pathlib.Path(r'C:\Users\PC\Downloads\train\train'); cache = ROOT / 'cache' / 'train_v4'
    want = {r['id'] for r in read_jsonl(ROOT / 'logs' / 'v9_train.jsonl') if r['status'] == 'abstain' and r['info'] == 'deny-stock'}
    gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')}
qs = [q for q in read_jsonl(split / 'questions.jsonl') if q['id'] in want]
by = collections.defaultdict(list)
for q in qs:
    by[q['business_id']].append(q)
st = collections.Counter()
for biz, bq in sorted(by.items()):
    db = db_for(split, biz, cache)
    for q in bq:
        p, k, info = common._predict_strict(q, db)
        s = score(p, gold[q['id']]) if gold else 'pub'
        st[(k, s)] += 1
        g = gold.get(q['id'], {})
        print(f"{s:7s} {k:22s} {biz[-3:]} p={json.dumps(p.get('answer'), ensure_ascii=False)[:60]} g={json.dumps(g.get('answer'), ensure_ascii=False)[:60]}({g.get('type')}) {str(info)[:30]} | {q['question'][:100]}")
    db.close()
print(dict(st))
