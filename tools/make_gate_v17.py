"""13/11/2026 v17: gate_v17.json = gate.json (v15) + mo products-min-orders (sau khi bo dong Phi phuc vu: train 4/0, logs/s124_eval_pmo.txt).
  py -X utf8 tools\\make_gate_v17.py  -> config\\gate_v17.json, chep de config\\gate.json (ban cu config\\gate.json.bak_v17)
"""
import json, pathlib, shutil
ROOT = pathlib.Path(__file__).resolve().parents[1]
g = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))
g['kinds']['products-min-orders'] = {'correct': 4, 'wrong': 0, 'precision': 1.0, 'allowed': True,
                                     'note': 'v17 13/11/2026: bo dong Phi phuc vu (DATAMATE_NOFEE) -> train 4/0 -> mo'}
(ROOT / 'config' / 'gate_v17.json').write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding='utf-8')
shutil.copy(ROOT / 'config' / 'gate.json', ROOT / 'config' / 'gate.json.bak_v17')
shutil.copy(ROOT / 'config' / 'gate_v17.json', ROOT / 'config' / 'gate.json')
print('ok', g['kinds']['products-min-orders'])
