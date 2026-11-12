"""02/11/2026 v11: vi sao service.py (z-*) khong tra loi dev_012."""
import json, pathlib, sys, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl  # noqa
import service as S  # noqa
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
print('gate z-*', {k: v for k, v in gate.items() if k.startswith('z-')})
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v10.jsonl')}
P = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
qs = [q for q in read_jsonl(P / 'questions.jsonl') if q['business_id'] == 'dev_012']
print('dev_012 q', len(qs), 'answered', sum(sub[q['id']]['type'] != 'abstain' for q in qs))
d = S.load.__wrapped__(str(P / 'data' / 'dev_012'))
print('load', None if d is None else (len(d['tickets']), d['staff']))
if d:
    print('wm', S.worker_map(d))
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
c = collections.Counter(ck[q['id']]['kind'] for q in qs if q['id'] in ck)
print('ckpt kinds', c)
for q in qs:
    r = ck.get(q['id'], {})
    print(sub[q['id']]['type'][:7], r.get('kind'), str(r.get('info'))[:40], '|', q['question'])
