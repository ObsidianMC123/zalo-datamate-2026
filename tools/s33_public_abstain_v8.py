"""02/11/2026: liet ke cau public v8 dang abstain, nhom theo biz + kind (checkpoint).
py -X utf8 tools\\s33_public_abstain_v8.py > logs\\s33_public_abstain_v8.txt
"""
import collections, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
split = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
def rj(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
sub = {r['id']: r for r in rj(ROOT / 'submissions' / 'public_v8.jsonl')}
qs = rj(split / 'questions.jsonl')
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
ab = [q for q in qs if sub[q['id']]['type'] == 'abstain']
print('abstain', len(ab), 'of', len(qs))
bk = collections.Counter(); bb = collections.Counter()
for q in ab:
    c = ck.get(q['id'], {})
    bk[c.get('kind')] += 1; bb[q['business_id']] += 1
print('by kind', bk.most_common())
print('by biz', sorted(bb.items()))
for q in sorted(ab, key=lambda q: (q['business_id'], str(ck.get(q['id'], {}).get('kind')))):
    c = ck.get(q['id'], {})
    print(f"{q['business_id'][-3:]} {str(c.get('kind'))[:22]:22s} {q['id']} | {q['question']}")
