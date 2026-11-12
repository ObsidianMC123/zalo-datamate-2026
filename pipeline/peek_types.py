import json, collections, sys
sys.path.insert(0, r"D:\workspacezalo\pipeline")
from common import norm
T = r"C:\Users\PC\Downloads\train\train"
qs = {json.loads(l)["id"]: json.loads(l) for l in open(T + r"\questions.jsonl", encoding="utf-8")}
gs = [json.loads(l) for l in open(T + r"\answers.jsonl", encoding="utf-8")]
print(collections.Counter(g["type"] for g in gs))
det = {}
for l in open(r"D:\workspacezalo\logs\train_eval_details.jsonl", encoding="utf-8"):
    d = json.loads(l); det[d["id"]] = d
c = collections.Counter()
for g in gs:
    d = det.get(g["id"])
    c[(g["type"], d["status"] if d else "?")] += 1
print(c)
un = [g for g in gs if g["type"] == "unanswerable"]
for g in un[:25]:
    print("UNANS", qs[g["id"]]["business_id"], qs[g["id"]]["question"], g.get("answer"))
