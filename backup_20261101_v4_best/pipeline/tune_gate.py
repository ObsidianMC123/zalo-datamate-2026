"""Chọn ngưỡng gate trung thực: leave-one-business-out (gate của doanh nghiệp X học từ 29 doanh nghiệp còn lại).
  py pipeline\\tune_gate.py            -> in PA LOBO theo từng ngưỡng
  py pipeline\\tune_gate.py --write 0.6 -> ghi config/gate.json với ngưỡng đó (học trên toàn train trừ biz_129)
"""
import argparse, collections, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--write", type=float, default=None)
ap.add_argument("--min-support", type=int, default=5)
a = ap.parse_args()
rows = [json.loads(s) for s in (ROOT / "logs" / "train_eval_details.jsonl").open(encoding="utf-8")]
EXCL = {"biz_129"}  # doanh nghiệp đã dùng để viết luật


def stats(rs):
    st = collections.defaultdict(collections.Counter)
    for r in rs:
        if r["status"] != "abstain" and r["business_id"] not in EXCL:
            st[r["kind"]][r["status"]] += 1
    return st


def allowed(st, k, th):
    c = st.get(k, collections.Counter())
    n = c["correct"] + c["wrong"]
    return n >= a.min_support and c["correct"] / n >= th


bizs = sorted({r["business_id"] for r in rows})
for th in (0.0, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.9):
    tot = collections.Counter()
    for b in bizs:
        st = stats([r for r in rows if r["business_id"] != b])
        for r in rows:
            if r["business_id"] != b:
                continue
            s = r["status"]
            if s != "abstain" and not allowed(st, r["kind"], th):
                s = "abstain"
            tot[s] += 1
    n = sum(tot.values())
    tot_ex = None
    print(f"threshold={th:.2f}  LOBO PA={(tot['correct'] - tot['wrong']) / n:+.4f}  {dict(tot)}")

if a.write is not None:
    st = stats(rows)
    kinds = {}
    for k, c in st.items():
        n = c["correct"] + c["wrong"]
        kinds[k] = {"correct": c["correct"], "wrong": c["wrong"], "precision": round(c["correct"] / n, 4),
                    "allowed": allowed(st, k, a.write)}
    (ROOT / "config" / "gate.json").write_text(json.dumps({"min_precision": a.write, "min_support": a.min_support,
                                                           "kinds": kinds}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote config/gate.json; allowed:", sorted(k for k, v in kinds.items() if v["allowed"]))
