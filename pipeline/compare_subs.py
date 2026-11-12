import json, sys, collections
a = {json.loads(s)["id"]: json.loads(s) for s in open(sys.argv[1], encoding="utf-8")}
b_rows = [json.loads(s) for s in open(sys.argv[2], encoding="utf-8")]
b = {r["id"]: r for r in b_rows}
assert len(b_rows) == 1000 and len(b) == 1000, "need 1000 unique ids"
qs = [json.loads(s)["id"] for s in open(r"C:\Users\PC\Downloads\public_test\public_test\questions.jsonl", encoding="utf-8")]
assert [r["id"] for r in b_rows] == qs, "order/id mismatch"
c = collections.Counter()
for k in a:
    x, y = a[k]["type"] != "abstain", b[k]["type"] != "abstain"
    if x and not y: c["dropped"] += 1
    elif y and not x: c["new"] += 1
    elif x and y: c["same" if a[k].get("answer") == b[k].get("answer") and a[k]["type"] == b[k]["type"] else "changed"] += 1
print(dict(c), "answered_new=", sum(r["type"] != "abstain" for r in b_rows))
