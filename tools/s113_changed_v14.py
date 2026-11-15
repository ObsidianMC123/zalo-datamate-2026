"""13/11/2026: 12 cau public v13c -> v14 bi DOI dap an: in kind cu/moi + 2 dap an."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl  # noqa
a = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v13c.jsonl')}
b = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v14.jsonl')}
ck_old = json.loads((ROOT / 'logs' / 'public_test_checkpoint_v13.json').read_text(encoding='utf-8'))
ck_new = json.loads((ROOT / 'logs' / 'public_test_checkpoint_v14.json').read_text(encoding='utf-8'))
for i in a:
    if a[i]['type'] != 'abstain' and b[i]['type'] != 'abstain' and a[i].get('answer') != b[i].get('answer'):
        print(i, ck_old.get(i, {}).get('kind'), '->', ck_new[i]['kind'], '|', ck_new[i]['question'])
        print('    v13c:', json.dumps(a[i].get('answer'), ensure_ascii=False)[:150])
        print('    v14 :', json.dumps(b[i].get('answer'), ensure_ascii=False)[:150])
