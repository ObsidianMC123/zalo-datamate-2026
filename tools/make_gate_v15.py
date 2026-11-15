"""13/11/2026: config\\gate_v15.json = gate_v14.json + 3 kind v15 (do tren train bang tools\\s109_eval_v15.py).
k15-grp-orders khong co cau train nao -> mo vi cung cach dem don valid trong thang nhu orders-count (train 119/9) /
k15-minrev (9/0); nhom hang khop ten bo dau, ten trung nhieu nhom -> abstain.
  py -X utf8 tools\\make_gate_v15.py   (ghi config\\gate_v15.json va config\\gate.json; ban cu config\\gate.json.bak_v15)
"""
import json, pathlib, shutil
ROOT = pathlib.Path(__file__).resolve().parents[1]
shutil.copyfile(ROOT / 'config' / 'gate.json', ROOT / 'config' / 'gate.json.bak_v15')
g = json.loads((ROOT / 'config' / 'gate_v14.json').read_text(encoding='utf-8'))
for k, c, w in (('k15-minrev', 9, 0), ('k15-cgrp-avg', 1, 0), ('k15-grp-orders', 0, 0)):
    g['kinds'][k] = {'correct': c, 'wrong': w, 'precision': 1.0 if c else None, 'allowed': True,
                     'note': 'v15 13/11/2026 train (s109)'}
txt = json.dumps(g, ensure_ascii=False, indent=1)
for name in ('gate_v15.json', 'gate.json'):
    (ROOT / 'config' / name).write_text(txt, encoding='utf-8')
print('ok', sum(v['allowed'] for v in g['kinds'].values()), 'kind allowed')
