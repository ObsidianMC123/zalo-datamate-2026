"""v8b (02/11/2026): config\\gate_v8b.json = gate.json (v8) + mo cac kind z-* (so sua xe dev_012, pipeline/service.py).
z-* KHONG co cau train nao de kiem -> de rieng ban v8b, nop rieng 1 luot de do: (PA_v8b - PA_v8) x 1000 = dung - sai cua z-*."""
import json, pathlib
R = pathlib.Path(r'D:\workspacezalo\config')
g = json.loads((R / 'gate.json').read_text(encoding='utf-8'))
for k in ('z-tickets', 'z-warranty-tickets', 'z-top-worker-money', 'z-top-worker-tickets', 'z-worker-money', 'z-worker-tickets',
          'z-worker-commission', 'z-top-worker-commission', 'z-avg-paid-ticket'):
    g['kinds'][k] = {'correct': 0, 'wrong': 0, 'precision': None, 'allowed': True,
                     'note': 'v8b 02/11/2026: train khong co cau, dinh nghia theo README dev_012'}
(R / 'gate_v8b.json').write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding='utf-8')
print('gate_v8b kinds', len(g['kinds']))
