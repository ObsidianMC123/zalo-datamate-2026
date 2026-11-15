"""12/11/2026: train v12 - cau product-revenue / product-quantity: dung/sai, mau cau sai (de biet dinh nghia gold)."""
import collections, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
rows = [json.loads(l) for l in open(ROOT / 'logs' / 'v12_train.jsonl', encoding='utf-8') if l.strip()]
for k in ('product-revenue',):
    c = collections.Counter(r['status'] for r in rows if r['kind'] == k)
    print(k, dict(c))
    for r in rows:
        if r['kind'] == k and r['status'] == 'wrong':
            p = r['pred'].get('answer'); g = r['gold'].get('answer')
            ratio = (p / g) if isinstance(p, (int, float)) and isinstance(g, (int, float)) and g else None
            print(f"  {r['business_id']} p={p} g={r['gold'].get('type')}:{g} ratio={ratio and round(ratio, 4)} | {r['question']}")
