import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
PUB = pathlib.Path(r"C:\Users\PC\Downloads\public_test\public_test")
qs = {json.loads(s)["id"]: json.loads(s) for s in open(PUB / "questions.jsonl", encoding="utf-8")}
ck = json.load(open(ROOT / "logs" / "public_test_checkpoint.json", encoding="utf-8"))
subf = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "submissions" / "public_rule_gated.jsonl")
sub = [json.loads(s) for s in open(subf, encoding="utf-8")]
out = open(ROOT / "logs" / "answered_dump.txt", "w", encoding="utf-8")
n = 0
for r in sub:
    if r["type"] == "abstain": continue
    q = qs[r["id"]]; v = ck.get(r["id"], {})
    n += 1
    out.write(f"{n}|{r['id']}|{q['business_id']}|{q['as_of_date']}|{v.get('kind')}|{q['question']}|{r['type']}:{json.dumps(r.get('answer'), ensure_ascii=False)[:60]}\n")
out.close(); print(n)
