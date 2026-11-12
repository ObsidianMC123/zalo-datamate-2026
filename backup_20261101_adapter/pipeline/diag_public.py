"""Chan doan public: moi biz -> so cau tra loi, kind, thong ke DB (khong dung nhan)."""
import json, sqlite3, collections, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
PUB = pathlib.Path(r"C:\Users\PC\Downloads\public_test\public_test")
qs = {}
for s in open(PUB / "questions.jsonl", encoding="utf-8"):
    q = json.loads(s); qs[q["id"]] = q
sub = [json.loads(s) for s in open(ROOT / "submissions" / "public_rule_gated.jsonl", encoding="utf-8")]
ck = {}
p = ROOT / "logs" / "public_test_checkpoint.json"
if p.exists():
    try:
        ck = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        print("ck err", e)
print("checkpoint type", type(ck), (list(ck)[:3] if isinstance(ck, dict) else len(ck)))
by = collections.defaultdict(lambda: collections.Counter())
for r in sub:
    b = qs[r["id"]]["business_id"]
    by[b]["n"] += 1
    by[b][r["type"]] += 1
for b in sorted(by):
    c = by[b]
    dbp = ROOT / "cache" / "public" / f"{b}.sqlite"
    if not dbp.exists():
        cands = list((ROOT / "cache").rglob(f"{b}.sqlite"))
        dbp = cands[0] if cands else None
    st = ""
    if dbp:
        db = sqlite3.connect(dbp)
        o = db.execute("select count(*),min(order_date),max(order_date),sum(revenue),count(distinct status) from orders").fetchone()
        stat = db.execute("select status,count(*) from orders group by 1").fetchall()
        l = db.execute("select count(*),count(distinct product),sum(amount) from order_lines").fetchone()
        st = f"orders={o[0]} {o[1]}..{o[2]} rev={o[3]} status={stat} lines={l}"
    readme = (PUB / "data" / b / "README.md")
    title = readme.read_text(encoding="utf-8").splitlines()[0][:70] if readme.exists() else ""
    files = [x.name for x in (PUB / "data" / b).iterdir()]
    print(b, dict(c), "|", title, "|", files)
    print("    ", st)
