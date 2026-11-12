"""v11: so dap an repair.py voi service.py (public_v8b, kind z-*) tren cung cau."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, score  # noqa
b = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v8b.jsonl')}
v8 = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v8.jsonl')}
P = json.loads((ROOT / 'logs' / 's71_repair_public_preds.json').read_text(encoding='utf-8'))
for qid, (p, k) in P.items():
    if b[qid]['type'] != 'abstain' and v8[qid]['type'] == 'abstain':
        print(score(p, b[qid]), k, qid, p['answer'], 'v8b=', b[qid]['answer'])
print('v8b-only ids not in repair:', [q for q in b if b[q]['type'] != 'abstain' and v8[q]['type'] == 'abstain' and q not in P])
