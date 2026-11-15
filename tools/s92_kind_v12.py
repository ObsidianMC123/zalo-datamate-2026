"""12/11/2026: thong ke dung/sai theo kind tren logs\\v12_train.jsonl (KHONG gate) cho cac kind dang bi chan / chua co gate.
  py -X utf8 tools\\s92_kind_v12.py
"""
import collections, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
rows = [json.loads(l) for l in open(ROOT / 'logs' / 'v12_train.jsonl', encoding='utf-8') if l.strip()]
print('keys:', list(rows[0].keys()))
st = collections.defaultdict(collections.Counter)
for r in rows:
    st[r.get('kind')][r.get('status')] += 1
for k, c in sorted(st.items(), key=lambda x: -sum(x[1].values())):
    g = gate.get(k, {}).get('allowed')
    if g is True:
        continue
    print(f"{str(k):30s} allowed={g} {dict(c)}")
