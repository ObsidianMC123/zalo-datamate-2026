import json, collections as C
def load(p):
    return {r['id']: r for r in (json.loads(l) for l in open(p, encoding='utf-8') if l.strip())}
a = load(r'D:\workspacezalo\submissions\public_strict_v3.jsonl')
b = load(r'D:\workspacezalo\submissions\public_v4.jsonl')
raw = [l for l in open(r'D:\workspacezalo\submissions\public_v4.jsonl', encoding='utf-8') if l.strip()]
print('v4 lines', len(raw), 'unique ids', len(b), 'same id set as v3', set(a) == set(b))
ab = lambda r: r.get('type') == 'abstain'
c = C.Counter()
for k in a:
    x, y = a[k], b[k]
    if ab(x) and ab(y): c['both abstain'] += 1
    elif ab(x): c['new answer (v3 abstain)'] += 1
    elif ab(y): c['dropped (v4 abstain)'] += 1
    elif json.dumps(x.get('answer'), sort_keys=True) == json.dumps(y.get('answer'), sort_keys=True) and x.get('type') == y.get('type'): c['same answer'] += 1
    else: c['changed answer'] += 1
for k, v in c.most_common(): print(f'{k}: {v}')
