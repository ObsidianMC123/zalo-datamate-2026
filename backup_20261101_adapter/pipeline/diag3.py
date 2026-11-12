import json, pathlib, sys, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
PUB = pathlib.Path(r"C:\Users\PC\Downloads\public_test\public_test")
qs = {json.loads(s)["id"]: json.loads(s) for s in open(PUB / "questions.jsonl", encoding="utf-8")}
ck = json.load(open(ROOT / "logs" / "public_test_checkpoint.json", encoding="utf-8"))
biz = sys.argv[1] if len(sys.argv) > 1 else None
k0 = next(iter(ck.values()))
if not biz:
    print("CK sample:", json.dumps(k0, ensure_ascii=False)[:600])
sub = {json.loads(s)["id"]: json.loads(s) for s in open(ROOT / "submissions" / "public_rule_gated.jsonl", encoding="utf-8")}
cnt = collections.Counter()
for qid, v in ck.items():
    q = qs[qid]
    if biz and q["business_id"] != biz: continue
    pred = sub[qid]
    if pred.get("type") == "abstain": continue
    cnt[v.get("kind")] += 1
    print(q["business_id"], q["as_of_date"], "|", q["question"], "| kind=", v.get("kind"), "|", json.dumps(pred.get("answer"), ensure_ascii=False)[:80], pred.get("type"))
print(cnt)
