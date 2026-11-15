"""12/11/2026 v12: sidecols.side/drugs (dung chung solver.from_excel) co doi khi bat alias cot tieng Anh?
Chi kiem 5 biz co sheet bi them khoa (logs/s88_enhdr_sheets.txt). Copy DB ra thu muc tam de khong dung cache that."""
import hashlib, json, pathlib, shutil, sqlite3, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
sys.path.insert(0, str(ROOT / 'datamate'))
import solver  # noqa
import sidecols  # noqa
TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
PU = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
JOBS = [(TR, 'biz_105', 'cache/train_v4'), (TR, 'biz_124', 'cache/train_v4'), (TR, 'biz_126', 'cache/train_v4'),
        (PU, 'dev_003', 'cache/public_v11'), (PU, 'dev_004', 'cache/public_v11')]
bad = 0
for split, biz, cache in JOBS:
    out = []
    for on in (False, True):
        solver._ENHDR_ON = on
        sidecols._MEM.clear()
        tmp = pathlib.Path(tempfile.mkdtemp(prefix='s89_'))
        dbp = tmp / f'{biz}.sqlite'
        shutil.copy(ROOT / cache / f'{biz}.sqlite', dbp)
        db = sqlite3.connect(str(dbp))
        s = sidecols.side(db, (str(split), biz))
        d = sidecols.drugs(db, (str(split), biz))
        db.close()
        shutil.rmtree(tmp, ignore_errors=True)
        h = hashlib.sha1(json.dumps([s, d], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
        out.append((h, len(s['minute']), len(s['emp']), len(d['sku'])))
    same = out[0] == out[1]
    bad += not same
    print('OK  ' if same else 'DIFF', biz, 'off', out[0], 'on', out[1], flush=True)
print('TONG khac', bad)
print('[DONE-MARKER]')
