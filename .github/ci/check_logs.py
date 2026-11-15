"""Kiem ket qua 1 lan chay container theo BTC (docs/btc/docker_guideline.txt muc 3.2, 3.3, 10):
  python3 check_logs.py <questions.jsonl> <result_dir>
- submission.jsonl du moi id, moi dong co id + type (+ answer neu la kieu gia tri)
- logs/questions.jsonl: moi cau 1 ban ghi co id, answer, elapsed_ms (int >= 0), thinking (null / str / list[str])
Loi -> exit 1.
"""
import json, pathlib, sys

qs = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
res = pathlib.Path(sys.argv[2])
ids = [q["id"] for q in qs]
sub = [json.loads(l) for l in open(res / "submission.jsonl", encoding="utf-8") if l.strip()]
logs = [json.loads(l) for l in open(res / "logs" / "questions.jsonl", encoding="utf-8") if l.strip()]
err = []
VALUE = {"number", "percent", "string", "date", "boolean", "list", "table"}
if sorted(r["id"] for r in sub) != sorted(ids):
    err.append(f"submission ids khac de: {len(sub)} dong / {len(ids)} cau")
for r in sub:
    if r.get("type") not in VALUE | {"unanswerable", "abstain"}:
        err.append(f"type la: {r}")
    elif r["type"] in VALUE and "answer" not in r:
        err.append(f"thieu answer: {r}")
if sorted(r.get("id") for r in logs) != sorted(ids):
    err.append(f"log ids khac de: {len(logs)} ban ghi / {len(ids)} cau")
subm = {r["id"]: r for r in sub}
for r in logs:
    for k in ("id", "answer", "elapsed_ms", "thinking"):
        if k not in r:
            err.append(f"{r.get('id')} thieu {k}")
    e = r.get("elapsed_ms")
    if not (isinstance(e, int) and e >= 0):
        err.append(f"{r.get('id')} elapsed_ms sai: {e!r}")
    t = r.get("thinking")
    if not (t is None or isinstance(t, str) or (isinstance(t, list) and all(isinstance(x, str) for x in t))):
        err.append(f"{r.get('id')} thinking sai kieu")
    s = subm.get(r.get("id"), {})
    if r.get("answer", {}).get("type") != s.get("type") or r.get("answer", {}).get("answer") != s.get("answer"):
        err.append(f"{r.get('id')} answer trong log khac submission")
n_model = sum(1 for r in logs if r.get("model_calls"))
print(f"cau={len(ids)} submission={len(sub)} log={len(logs)} co_goi_model={n_model} "
      f"tra_loi={sum(r['type'] != 'abstain' for r in sub)} elapsed_ms_tb={sum(r.get('elapsed_ms', 0) for r in logs) / max(1, len(logs)):.0f}")
print("vi du log:", json.dumps(next((r for r in logs if r.get("model_calls")), logs[0] if logs else {}), ensure_ascii=False)[:1500])
if err:
    print("LOI", len(err))
    print("\n".join(err[:30]))
    sys.exit(1)
print("OK: dung dinh dang BTC")
