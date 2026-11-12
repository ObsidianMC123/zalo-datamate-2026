import collections, datetime as dt
from openpyxl import load_workbook
f = r"C:\Users\PC\Downloads\public_test\public_test\data\dev_001\So_chi_tiet_ban_hang.xlsx"
ws = load_workbook(f, read_only=True, data_only=True).worksheets[0]
rows = list(ws.iter_rows(values_only=True))
hdr = rows[3]; print(hdr)
st = collections.Counter(); cust = collections.Counter()
def num(x):
    if isinstance(x, (int, float)): return float(x)
    return float(str(x).replace(",", ""))
def d(x):
    if isinstance(x, dt.datetime): return x.date()
    s = str(x).strip()
    for fm in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"):
        try: return dt.datetime.strptime(s, fm).date()
        except: pass
    return None
orders = {}
bad = collections.Counter()
datefmt = collections.Counter()
for r in rows[4:]:
    if not r or r[0] is None: continue
    st[r[7]] += 1; cust[r[9]] += 1
    datefmt[type(r[0]).__name__ + ":" + (str(r[0])[:3] if not isinstance(r[0], dt.datetime) else "")] += 1
    dd = d(r[0])
    if dd is None: bad[str(r[0])] += 1; continue
    o = orders.setdefault(r[1], {"date": dd, "st": set(), "amt": 0.0})
    o["st"].add(r[7]); o["amt"] += num(r[6])
print("status", st.most_common())
print("cust", cust.most_common(8))
print("datefmt", datefmt.most_common(10)); print("bad dates", bad.most_common(5))
multi = [k for k, o in orders.items() if len(o["st"]) > 1]
print("orders", len(orders), "multi-status orders", len(multi), multi[:3])
def rev(a, b):
    def ok(s):
        s = " ".join(s).lower()
        return not any(x in s for x in ("hủy", "huỷ", "hoàn hàng", "trả"))
    return sum(o["amt"] for o in orders.values() if a <= o["date"] <= b and ok(o["st"]))
print("rev 2025-11", rev(dt.date(2025, 11, 1), dt.date(2025, 11, 30)))
print("rev 2026-01", rev(dt.date(2026, 1, 1), dt.date(2026, 1, 31)))
print("rev 2025-07..09", [rev(dt.date(2025, m, 1), dt.date(2025, m, 28 if m == 2 else 30)) for m in (7, 8, 9)])
