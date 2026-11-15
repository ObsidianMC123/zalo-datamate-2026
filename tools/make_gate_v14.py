"""12/11/2026: config\\gate_v14.json = gate_v13b.json + 4 kind v14 (do tren train bang tools\\s101_eval_v14.py).
k14-chain khong co cau train nao -> mo vi dung chung ham doanh thu thang voi k14-increase (19/0).
  py -X utf8 tools\\make_gate_v14.py   (ghi config\\gate_v14.json va config\\gate.json)
"""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
g = json.loads((ROOT / 'config' / 'gate_v13b.json').read_text(encoding='utf-8'))
for k, c, w in (('k14-list', 11, 0), ('k14-best', 14, 0), ('k14-increase', 19, 0), ('k14-chain', 0, 0)):
    g['kinds'][k] = {'correct': c, 'wrong': w, 'precision': 1.0 if c else None, 'allowed': True,
                     'note': 'v14 12/11/2026 train (s101)'}
txt = json.dumps(g, ensure_ascii=False, indent=1)
for name in ('gate_v14.json', 'gate.json'):
    (ROOT / 'config' / name).write_text(txt, encoding='utf-8')
print('ok', sum(v['allowed'] for v in g['kinds'].values()), 'kind allowed')
