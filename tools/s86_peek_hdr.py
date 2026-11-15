"""12/11/2026: in header (12 dong dau) moi sheet cua 1 thu muc biz, de so ban goc va ban hdr_en."""
import pathlib, sys
import openpyxl
for d in sys.argv[1:]:
    for p in sorted(pathlib.Path(d).glob('*')):
        print('==', p)
        if p.suffix.lower() == '.xlsx':
            wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
            for ws in wb:
                for ix, row in enumerate(ws.iter_rows(values_only=True, max_row=4)):
                    print('  ', ws.title, ix, [x for x in row][:20])
            wb.close()
        elif p.suffix.lower() == '.csv':
            print('  ', open(p, encoding='utf-8-sig', errors='replace').readline()[:300])
