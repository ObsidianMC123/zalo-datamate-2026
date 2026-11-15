"""15/11/2026: kiem file nop v22 (1000 dong / id rieng / dinh dang unanswerable) + so voi v21.
  py -X utf8 tools\\s145_check_v22.py
"""
import collections, json, pathlib
ROOT = pathlib.Path(r'D:\workspacezalo')
a = [json.loads(l) for l in open(ROOT / 'submissions' / 'public_v21.jsonl', encoding='utf-8')]
b = [json.loads(l) for l in open(ROOT / 'submissions' / 'public_v22.jsonl', encoding='utf-8')]
print('rows', len(b), 'ids', len({x['id'] for x in b}), 'bytes', (ROOT / 'submissions' / 'public_v22.jsonl').stat().st_size)
print('types', dict(collections.Counter(x['type'] for x in b)))
print('answered', sum(x['type'] != 'abstain' for x in b))
da = {x['id']: x for x in a}
diff = [(da[x['id']], x) for x in b if da[x['id']] != x]
print('khac v21:', len(diff))
for o, n in diff:
    print('  ', o, '->', n)
