"""Viec #2 (01/11/2026 23h): public_v8 bo het cau nhom hang ban chay (top-products) -> ban do cho luot 5 ngay 02/11.
Diem that cua nhom (dung - sai) = (PA_v8 - PA_v8_bo_top) * 1000.  Khong sua code du an, chi doc submission + checkpoint.
  py -X utf8 tools\\make_v8_minus_top.py
"""
import collections as C, json, pathlib
W = pathlib.Path(r'D:\workspacezalo')
ck = json.load(open(W / 'logs' / 'public_test_checkpoint.json', encoding='utf-8'))
base = [json.loads(l) for l in open(W / 'submissions' / 'public_v8.jsonl', encoding='utf-8') if l.strip()]
answered = [p for p in base if p['type'] != 'abstain']
print('public_v8: dong', len(base), '| tra loi', len(answered))
print('checkpoint co du id:', all(p['id'] in ck for p in base), '| keys mau:', list(next(iter(ck.values())).keys()))


def ck_ans(i):
    c = ck[i]; p = c.get('pred') or c
    return p.get('type'), p.get('answer')


# checkpoint co the la cua lan chay sau (v8b) -> kiem khop voi v8 tren cac cau v8 tra loi
mis = [p['id'] for p in answered if ck_ans(p['id']) != (p['type'], p.get('answer'))]
print('cau v8 tra loi ma checkpoint KHAC dap an:', len(mis), mis[:5])
kinds = C.Counter(ck[p['id']]['kind'] for p in answered)
print('kind cua cau v8 tra loi:', dict(kinds.most_common()))
TOP = {'top-products'}  # chi dung kind sai 23/73 tren train; y-tet-top-product (v8 moi, 3 cau) GIU de so do sach
print('nhom bo:', sorted(TOP))
rows, drop = [], C.Counter()
for p in base:
    if p['type'] != 'abstain' and ck[p['id']]['kind'] in TOP:
        rows.append({'id': p['id'], 'type': 'abstain'}); drop[ck[p['id']]['kind']] += 1
    else:
        rows.append(p)
assert len(rows) == 1000 and len({r['id'] for r in rows}) == 1000 and [r['id'] for r in rows] == [p['id'] for p in base]
f = W / 'submissions' / 'ablation_v8' / 'public_v8_minus_top_products.jsonl'
f.parent.mkdir(exist_ok=True)
with open(f, 'w', encoding='utf-8', newline='\n') as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
print(f'WROTE {f}: bo {sum(drop.values())} cau {dict(drop)}, con tra loi {sum(r["type"] != "abstain" for r in rows)}')
