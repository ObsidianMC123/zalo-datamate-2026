"""Viec 5 (02/11): liet ke cau public dang abstain theo v6 (checkpoint public_test), nhom theo kind/info.
In: bang dem theo kind, roi tung cau kind|info|biz|question (bo dau)."""
import json, pathlib, sys, collections
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
sub_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / 'submissions' / 'public_v6.jsonl')
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
sub = {json.loads(l)['id']: json.loads(l) for l in open(sub_path, encoding='utf-8') if l.strip()}
rows = []
for qid, c in ck.items():
    if sub[qid]['type'] != 'abstain':
        continue
    info = str(c.get('info') or '')
    if info.upper().startswith(('SELECT', 'WITH')):
        info = 'gated'
    rows.append((c['kind'] or '', info[:40], c['business_id'][-2:], norm(c['question']), qid))
cnt = collections.Counter((r[0], r[1][:20]) for r in rows)
print('TOTAL abstain', len(rows))
for k, v in cnt.most_common():
    print(f'{v:4d}  {k[0]} | {k[1]}')
print('=' * 60)
rows.sort()
for r in rows:
    print('|'.join(r))
