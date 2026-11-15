"""12/11/2026 v12: kiem tra hoi quy cho alias ten cot tieng Anh (solver.from_excel).
Nap Store cua MOI biz train + public 2 lan (ENHDR tat / bat) va so dau van tay don/dong/san pham/khach.
Ky vong: 0 biz khac nhau (du lieu that toan tieng Viet). Chi DOC du lieu.
  py -X utf8 tools\\s84_enhdr_regress.py > logs\\s84_enhdr_regress.txt
"""
import hashlib, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datamate'))
import solver  # noqa

SPLITS = [pathlib.Path(r'C:\Users\PC\Downloads\train\train\data'),
          pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test\data')]


def fp(st):
    h = hashlib.sha1()
    for o in sorted(st.orders.values(), key=lambda o: o['id']):
        h.update(repr(sorted(o.items())).encode())
    for x in st.lines:
        h.update(repr(sorted(x.items())).encode())
    h.update(repr(sorted(st.products.items())).encode())
    h.update(repr(sorted(st.customers.items())).encode())
    return h.hexdigest()[:12], len(st.orders), len(st.lines)


diff = 0
n = 0
t0 = time.time()
part, nparts = (int(x) for x in (sys.argv[1].split('/') if len(sys.argv) > 1 else ('0', '1')))
allbiz = [b for sp in SPLITS for b in sorted(p for p in sp.iterdir() if p.is_dir())]
for ix, biz in enumerate(allbiz):
    sp = biz.parent
    if ix % nparts != part:
        continue
    if True:
        res = []
        for on in (False, True):
            solver._ENHDR_ON = on
            try:
                res.append(fp(solver.Store(biz)))
            except Exception as e:  # noqa
                res.append(('ERR ' + type(e).__name__ + ' ' + str(e)[:80], 0, 0))
        n += 1
        same = res[0] == res[1]
        diff += not same
        print(f"{'OK  ' if same else 'DIFF'} {sp.parent.name}/{biz.name} off={res[0]} on={res[1]}", flush=True)
print(f'TONG {n} biz, khac {diff}, {time.time() - t0:.1f}s')
print('[DONE-MARKER]')
