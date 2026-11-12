"""v11: quet cot Ghi chu / Trang thai cua moi xlsx/csv (train+public): gia tri nao co 'tra/huy/hoan/bom'
ma solver.status() van coi la 'valid'."""
import collections, pathlib, re, sys, csv
from openpyxl import load_workbook
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datamate'))
from solver import status, norm  # noqa
COLS = re.compile(r"ghi chu|trang thai|tinh trang|note|dien giai|status")
out = collections.defaultdict(collections.Counter)
for split in (r'C:\Users\PC\Downloads\public_test\public_test\data', r'C:\Users\PC\Downloads\train\train\data'):
    for biz in sorted(pathlib.Path(split).iterdir()):
        for f in sorted(biz.glob('*.xlsx')):
            if f.stat().st_size > 8e6:
                continue
            try:
                wb = load_workbook(f, read_only=True, data_only=True)
            except Exception:
                continue
            for ws in wb:
                it = ws.iter_rows(values_only=True)
                idx = None
                for i, r in enumerate(it):
                    if i > 6:
                        break
                    h = [norm(x) if x is not None else '' for x in r]
                    c = [j for j, x in enumerate(h) if COLS.search(x)]
                    if c and sum(bool(x) for x in h) >= 3:
                        idx = c; break
                if not idx:
                    continue
                for r in it:
                    for j in idx:
                        if j < len(r) and isinstance(r[j], str):
                            s = r[j]; n = norm(s)
                            if re.search(r"\b(?:tra|huy|hoan|bom|doi)\b", n) and status(s) == 'valid':
                                out[biz.name][s.strip()[:40]] += 1
            wb.close()
        if out.get(biz.name):
            print(biz.name, dict(out[biz.name].most_common(10)), flush=True)
