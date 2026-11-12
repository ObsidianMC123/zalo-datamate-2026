"""02/11/2026 v10: ly do abstain theo kind (train v9 + public v9)."""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl  # noqa
kinds = set(sys.argv[1].split(','))
tr = read_jsonl(ROOT / 'logs' / 'v9_train.jsonl')
c = collections.Counter(); cb = collections.Counter()
for r in tr:
    if r['kind'] in kinds and r['status'] == 'abstain':
        c[(r['kind'], str(r['info'])[:40])] += 1; cb[(r['kind'], r['business_id'], r['gold']['type'])] += 1
print('TRAIN reasons'); [print(' ', n, k) for k, n in c.most_common(20)]
print('TRAIN biz'); [print(' ', n, k) for k, n in sorted(cb.items())]
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v9.jsonl')}
c = collections.Counter()
for qid, x in ck.items():
    if x['kind'] in kinds and sub[qid]['type'] == 'abstain':
        c[(x['kind'], x['business_id'], str(x['info'])[:40])] += 1
print('PUBLIC'); [print(' ', n, k) for k, n in sorted(c.items())]
