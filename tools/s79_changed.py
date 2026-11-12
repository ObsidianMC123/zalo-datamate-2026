"""v11: cau doi dap an giua 2 file public: theo biz/kind + vai vi du."""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl  # noqa
a = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / sys.argv[1])}
b = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / sys.argv[2])}
qs = {q['id']: q for q in read_jsonl(r'C:\Users\PC\Downloads\public_test\public_test\questions.jsonl')}
ck = json.loads((ROOT / 'logs' / sys.argv[3]).read_text(encoding='utf-8'))
c = collections.Counter()
for i in a:
    if a[i]['type'] != 'abstain' and b[i]['type'] != 'abstain' and json.dumps(a[i].get('answer')) != json.dumps(b[i].get('answer')):
        q = qs[i]; k = ck.get(i, {}).get('kind')
        c[(q['business_id'], k)] += 1
        print(q['business_id'], k, i, json.dumps(a[i].get('answer'), ensure_ascii=False)[:50], '->', json.dumps(b[i].get('answer'), ensure_ascii=False)[:50], '|', q['question'][:90])
print(c)
