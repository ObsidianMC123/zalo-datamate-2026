"""In tat ca cau public dang abstain (theo checkpoint v5) dang gon: kind|info|biz|question (bo dau)."""
import json, pathlib, sys
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
sub = {json.loads(l)['id']: json.loads(l) for l in open(ROOT / 'submissions' / 'public_v5.jsonl', encoding='utf-8') if l.strip()}
rows = []
for qid, c in ck.items():
    if sub[qid]['type'] != 'abstain':
        continue
    info = str(c.get('info') or '')
    if info.upper().startswith(('SELECT', 'WITH')):
        info = 'gated'
    rows.append((c['kind'] or '', info[:28], c['business_id'][-2:], norm(c['question'])))
rows.sort()
for r in rows:
    print('|'.join(r))
