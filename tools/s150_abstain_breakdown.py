import json, collections, glob, os, sys
sys.stdout.reconfigure(encoding="utf-8")
W = r"D:\workspacezalo"
sub = os.path.join(W, "submissions", "public_v22.jsonl")
rows = [json.loads(l) for l in open(sub, encoding="utf-8") if l.strip()]
print("rows", len(rows), "keys", list(rows[0].keys()))
ab = [r for r in rows if r.get("answer") in (None, "", []) or str(r.get("type", "")).lower() in ("abstain", "none")]
print("abstain-like", len(ab))
# find public questions
qs = {}
for p in glob.glob(r"C:\Users\PC\Downloads\public_test\public_test\**\*.json*", recursive=True)[:50]:
    try:
        txt = open(p, encoding="utf-8").read()
    except Exception:
        continue
    for line in txt.splitlines():
        try:
            o = json.loads(line)
        except Exception:
            continue
        if isinstance(o, dict) and "id" in o and "question" in o:
            qs[o["id"]] = (o.get("biz_id") or o.get("business_id") or o.get("biz"), o["question"])
print("questions found", len(qs))
idk = "id" if "id" in rows[0] else list(rows[0].keys())[0]
c = collections.Counter(qs.get(r[idk], ("?", ""))[0] for r in ab)
print("abstain by biz", c.most_common())
tot = collections.Counter(v[0] for v in qs.values())
print("total by biz", tot.most_common())
