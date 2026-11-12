"""v8 (02/11/2026): them cac kind y-* vao config\\gate.json (ban cu: gate.json.bak_v7)."""
import json, pathlib
p = pathlib.Path(r'D:\workspacezalo\config\gate.json')
g = json.loads(p.read_text(encoding='utf-8'))
N = 'v8 02/11/2026 train (tools/s26_eval_v8.py, chi cau v7 abstain)'
add = {
    'y-group-share': (36, 0, N), 'y-group-revenue': (19, 0, N),
    'y-orders-min-rev': (7, 1, N + '; 1 sai biz_112 2325 vs gold 2345 chua ro dinh nghia'),
    'y-days-min-rev': (4, 0, N), 'y-tet-top-product': (1, 0, N + ' (it mau)'),
    'y-tet-vs-before-pct': (1, 0, N + ' (it mau)'), 'y-tet-yoy-pct': (2, 0, N + ' (it mau)'),
    'y-tet-revenue': (0, 0, 'v8: train khong co cau; cung khoang Tet voi y-tet-*-pct (dung 3/3)'),
    'y-tet-orders': (0, 0, 'v8: train khong co cau'), 'y-tet-vs-before-diff': (0, 0, 'v8: train khong co cau'),
}
for k, (c, w, note) in add.items():
    g['kinds'][k] = {'correct': c, 'wrong': w, 'precision': round(c / (c + w), 3) if c + w else None, 'allowed': True, 'note': note}
p.write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding='utf-8')
print('ok', len(g['kinds']), sorted(k for k in g['kinds'] if k.startswith('y-')))
