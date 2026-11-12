import sys, pathlib, csv, sqlite3
from openpyxl import load_workbook
P = pathlib.Path(sys.argv[1])
N = int(sys.argv[2]) if len(sys.argv) > 2 else 6
print((P / "README.md").read_text(encoding="utf-8")[:3000])
for f in sorted(P.iterdir()):
    if f.suffix == ".xlsx":
        wb = load_workbook(f, read_only=True, data_only=True)
        for ws in wb.worksheets:
            print(f"--- {f.name} / {ws.title} dims={ws.max_row}x{ws.max_column}")
            for i, r in enumerate(ws.iter_rows(values_only=True)):
                if i >= N: break
                print("   ", [c for c in r][:20])
    elif f.suffix == ".csv":
        print(f"--- {f.name}")
        with open(f, encoding="utf-8-sig", newline="") as fh:
            for i, r in enumerate(csv.reader(fh)):
                if i >= N: break
                print("   ", r[:20])
    elif f.suffix == ".sqlite":
        db = sqlite3.connect(f)
        for (t, s) in db.execute("select name, sql from sqlite_master where type='table'"):
            print("---", t, s[:300])
            for r in db.execute(f"select * from [{t}] limit {N}"):
                print("   ", r)
