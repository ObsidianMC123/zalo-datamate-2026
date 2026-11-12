import json, sqlite3, collections, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
for split, P in (("train", r"C:\Users\PC\Downloads\train\train"), ("public_test", r"C:\Users\PC\Downloads\public_test\public_test")):
    P = pathlib.Path(P)
    qs = [json.loads(s) for s in open(P / "questions.jsonl", encoding="utf-8")]
    asof = collections.defaultdict(set)
    for q in qs:
        asof[q["business_id"]].add(q["as_of_date"])
    print("==", split)
    for b in sorted(asof):
        dbp = ROOT / "cache" / split / f"{b}.sqlite"
        mx = mn = None
        if dbp.exists():
            mn, mx = sqlite3.connect(dbp).execute("select min(order_date),max(order_date) from orders").fetchone()
        a = sorted(asof[b])
        print(b, "asof", a[0], "..", a[-1], len(a), "| data", mn, "..", mx)
