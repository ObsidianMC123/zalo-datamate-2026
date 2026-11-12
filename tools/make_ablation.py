"""Sinh cac file nop 'bo bot 1 nhom kind' tu public_v5 de do diem THAT cua tung nhom tren public.
Diem cua nhom G (so cau dung - so cau sai) = (PA_v5 - PA_v5_bo_G) * 1000.
  py -X utf8 tools\\make_ablation.py
"""
import collections as C, json, pathlib
W = pathlib.Path(r'D:\workspacezalo')
ck = json.load(open(W / 'logs' / 'public_test_checkpoint.json', encoding='utf-8'))
base = [json.loads(l) for l in open(W / 'submissions' / 'public_v5.jsonl', encoding='utf-8') if l.strip()]
GROUPS = {
    'A_revenue': {'revenue'},
    'B_growth': {'growth-pct'},
    'C_orders': {'orders-count', 'average-order', 'cancel-rate', 'cancel-count'},
}
out_dir = W / 'submissions' / 'ablation_v5'
out_dir.mkdir(exist_ok=True)
answered = [p for p in base if p['type'] != 'abstain']
used = set()
for name, kinds in GROUPS.items():
    rows, drop = [], 0
    for p in base:
        if p['type'] != 'abstain' and ck[p['id']]['kind'] in kinds:
            rows.append({'id': p['id'], 'type': 'abstain'}); drop += 1; used.add(p['id'])
        else:
            rows.append(p)
    assert len(rows) == 1000 and len({r['id'] for r in rows}) == 1000
    f = out_dir / f'public_v5_minus_{name}.jsonl'
    with open(f, 'w', encoding='utf-8') as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(f'{f.name}: bo {drop} cau, con tra loi {sum(r["type"] != "abstain" for r in rows)}')
rest = C.Counter(ck[p['id']]['kind'] for p in answered if p['id'] not in used)
print(f'D_con_lai (tinh suy ra, khong can nop): {sum(rest.values())} cau', dict(rest.most_common()))
