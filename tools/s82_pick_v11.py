"""02/11/2026: chon biz train co nhieu cau v11 tra loi KHAC v8 nhat (de docker sim v11 chay qua code moi v9-v11)."""
import collections, json, pathlib
L = pathlib.Path(__file__).resolve().parents[1] / 'logs'
v8 = {d['id']: d for d in map(json.loads, open(L / 'v8_train.jsonl', encoding='utf-8'))}
c = collections.Counter(); k = collections.Counter()
for d in map(json.loads, open(L / 'v11_train.jsonl', encoding='utf-8')):
    o = v8.get(d['id'])
    p, q = d['pred'], (o or {}).get('pred', {})
    if (p.get('type'), p.get('answer')) != (q.get('type'), q.get('answer')):
        c[d.get('business_id') or d.get('biz') or d['id']] += 1; k[d['kind']] += 1
print('biz:', c.most_common(12))
print('kinds:', k.most_common(25))
print('keys', list(d.keys()))
