import sys, glob, collections as C
sys.path.insert(0, r'D:\workspacezalo\datamate')
from solver import SUBTOTAL_RE, norm, is_subtotal_row
from openpyxl import load_workbook
for d in sys.argv[1:]:
    hits = C.Counter(); textmatch = C.Counter(); ex = []
    for p in glob.glob(d + r'\*.xlsx'):
        wb = load_workbook(p, data_only=True, read_only=True)
        for ws in wb:
            for r in ws.iter_rows(values_only=True):
                m = [x for x in r if isinstance(x, str) and SUBTOTAL_RE.match(norm(x))]
                if m:
                    textmatch[m[0][:20]] += 1
                    if is_subtotal_row(r):
                        hits[m[0][:12]] += 1
                    elif len(ex) < 3:
                        ex.append(r)
    print(d.split('\\')[-1], 'skipped', sum(hits.values()), hits.most_common(5), '| text-only matches', sum(textmatch.values()), 'not-skipped examples', ex)
