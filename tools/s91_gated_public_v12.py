"""12/11/2026: cau public v12 bi GATE chan (co du doan nhung kind allowed=False) -> liet ke theo kind.
  py -X utf8 tools\\s91_gated_public_v12.py -> logs\\s91_gated_public_v12.txt
"""
import collections, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint_v12.json').read_text(encoding='utf-8'))
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
sub = {r['id']: r for r in map(json.loads, open(ROOT / 'submissions' / 'public_v12.jsonl', encoding='utf-8'))}
k0 = next(iter(ck))
print('checkpoint keys mau:', k0, list(ck[k0].keys()) if isinstance(ck[k0], dict) else type(ck[k0]))
ct = collections.Counter(); lines = []
for i, c in ck.items():
    if i not in sub or sub[i]['type'] != 'abstain':
        continue
    k = c.get('kind'); p = c.get('pred') or c.get('prediction') or {}
    ct[(k, (p or {}).get('type', '?'))] += 1
    lines.append(f"{k:28s} {json.dumps(p, ensure_ascii=False)[:90]:90s} | {c.get('question', '')}")
with open(ROOT / 'logs' / 's91_gated_public_v12.txt', 'w', encoding='utf-8') as f:
    for (k, t), n in ct.most_common():
        f.write(f"{n:4d} {k} {t} allowed={gate.get(k, {}).get('allowed')}\n")
    f.write('\n'.join(sorted(lines)))
for (k, t), n in ct.most_common(40):
    print(f"{n:4d} {k} {t} allowed={gate.get(k, {}).get('allowed')} c/w={gate.get(k, {}).get('correct')}/{gate.get(k, {}).get('wrong')}")
