"""12/11/2026: cau public v12 abstain cua kind revenue / orders-count / product-quantity / time-period: in kem info (ly do).
  py -X utf8 tools\\s94_abstain_reason_v12.py -> logs\\s94_abstain_reason_v12.txt
"""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint_v12.json').read_text(encoding='utf-8'))
K = ('revenue', 'orders-count', 'product-quantity', 'time-period-not-understood', 'top-products', 'product-revenue')
lines = []
for i, c in ck.items():
    if c['pred'].get('type') == 'abstain' and c['kind'] in K:
        lines.append(f"{c['kind']:16s} {c['business_id'][-3:]} {str(c.get('info'))[:80]:80s} | {c['question']}")
(ROOT / 'logs' / 's94_abstain_reason_v12.txt').write_text('\n'.join(sorted(lines)), encoding='utf-8')
print(len(lines))
