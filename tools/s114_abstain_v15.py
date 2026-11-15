"""13/11/2026: cau public v15 dang abstain -> chia theo topic + kind (tu checkpoint) + biz.
  py -X utf8 tools\\s114_abstain_v15.py [public_v15.jsonl] -> logs\\s114_public_abstain_v15.txt
"""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import importlib.util
spec = importlib.util.spec_from_file_location('s90', ROOT / 'tools' / 's90_abstain_v12.py')
src = (ROOT / 'tools' / 's90_abstain_v12.py').read_text(encoding='utf-8').split("\n\nname = sys.argv")[0]
ns = {'__file__': str(ROOT / 'tools' / 's90_abstain_v12.py')}
exec(compile(src, 's90', 'exec'), ns)
topic, read_jsonl = ns['topic'], ns['read_jsonl']

name = sys.argv[1] if len(sys.argv) > 1 else 'public_v15.jsonl'
qs = {q['id']: q for q in read_jsonl(pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test') / 'questions.jsonl')}
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
sub = read_jsonl(ROOT / 'submissions' / name)
ct = collections.Counter(); ck_kind = collections.Counter(); out = []
tk = collections.Counter()
for r in sub:
    if r['type'] != 'abstain':
        continue
    q = qs[r['id']]; b = q['business_id'][-3:]
    c = ck.get(r['id'], {})
    kind = c.get('kind') or '?'
    info = str(c.get('info', ''))[:80]
    t = topic(q['question']); ct[t] += 1; ck_kind[kind] += 1; tk[(t, kind)] += 1
    out.append(f"{t:9s} {kind:24s} {b} {q['id']} {q.get('as_of_date','')} | {q['question']} || {info}")
with open(ROOT / 'logs' / 's114_public_abstain_v15.txt', 'w', encoding='utf-8') as f:
    f.write(f'PUBLIC {name} abstain {sum(ct.values())}\n')
    f.write('topic: ' + str(dict(ct.most_common())) + '\n')
    f.write('kind: ' + str(dict(ck_kind.most_common())) + '\n')
    f.write('\n'.join(sorted(out)))
print('abstain', sum(ct.values()))
print('topic', dict(ct.most_common()))
print('kind', dict(ck_kind.most_common(40)))
