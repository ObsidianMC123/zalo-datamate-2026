"""Chấm pipeline trên TRAIN (có đáp án) -> PA tổng, PA theo doanh nghiệp, độ chính xác theo loại câu (kind).
Sinh config/gate.json: danh sách kind được phép trả lời (precision đủ cao), còn lại abstain.

  py pipeline\\evaluate_train.py --train C:\\Users\\PC\\Downloads\\train\\train
"""
from __future__ import annotations
import argparse, collections, json, pathlib, time
from common import ROOT, read_jsonl, db_for, predict_one, score

ap = argparse.ArgumentParser()
ap.add_argument("--train", required=True)
ap.add_argument("--cache", default=str(ROOT / "cache" / "train"))
ap.add_argument("--min-precision", type=float, default=0.50,
                help="kind chỉ được trả lời khi correct/(correct+wrong) >= ngưỡng này (lý thuyết: >0.5)")
ap.add_argument("--min-support", type=int, default=5)
ap.add_argument("--exclude-for-gate", default="biz_129",
                help="doanh nghiệp đã dùng để viết luật -> không dùng khi tính gate (tránh tự chấm)")
ap.add_argument("--only", default="", help="vd: biz_104,biz_105 để chạy thử")
a = ap.parse_args()

split = pathlib.Path(a.train)
qs = read_jsonl(split / "questions.jsonl")
gold = {g["id"]: g for g in read_jsonl(split / "answers.jsonl")}
only = set(filter(None, a.only.split(",")))
bybiz = collections.defaultdict(list)
for q in qs:
    if not only or q["business_id"] in only:
        bybiz[q["business_id"]].append(q)

details, t0 = [], time.monotonic()
for biz in sorted(bybiz):
    db = db_for(split, biz, pathlib.Path(a.cache))
    c = collections.Counter()
    for q in bybiz[biz]:
        pred, kind, info = predict_one(q, db)
        st = score(pred, gold[q["id"]])
        c[st] += 1
        details.append({"business_id": biz, "id": q["id"], "kind": kind, "status": st,
                        "question": q["question"], "pred": pred, "gold": gold[q["id"]], "info": info})
    db.close()
    n = sum(c.values())
    print(f"{biz}: n={n} correct={c['correct']} wrong={c['wrong']} abstain={c['abstain']} PA={(c['correct'] - c['wrong']) / n:+.4f}", flush=True)

# ----- per-kind stats (gate) -----
kind_stats = collections.defaultdict(collections.Counter)
for d in details:
    if d["status"] != "abstain" and d["business_id"] not in a.exclude_for_gate.split(","):
        kind_stats[d["kind"]][d["status"]] += 1
gate = {}
for k, c in sorted(kind_stats.items()):
    n = c["correct"] + c["wrong"]
    prec = c["correct"] / n if n else 0
    gate[k] = {"correct": c["correct"], "wrong": c["wrong"], "precision": round(prec, 4),
               "allowed": n >= a.min_support and prec >= a.min_precision}


def pa(rows, gated):
    cc = collections.Counter()
    for d in rows:
        st = d["status"]
        if gated and st != "abstain" and not gate.get(d["kind"], {}).get("allowed"):
            st = "abstain"
        cc[st] += 1
    n = sum(cc.values()) or 1
    return dict(cc), round((cc["correct"] - cc["wrong"]) / n, 4)


raw_c, raw_pa = pa(details, False)
g_c, g_pa = pa(details, True)
held = [d for d in details if d["business_id"] not in a.exclude_for_gate.split(",")]
print("\nKIND STATS (excluding", a.exclude_for_gate, ")")
for k, v in sorted(gate.items(), key=lambda kv: -(kv[1]["correct"] + kv[1]["wrong"])):
    print(f"  {'OK ' if v['allowed'] else 'NO '} {k:32s} correct={v['correct']:4d} wrong={v['wrong']:4d} precision={v['precision']:.3f}")
print(f"\nN={len(details)}  RAW   {raw_c}  PA={raw_pa:+.4f}")
print(f"N={len(details)}  GATED {g_c}  PA={g_pa:+.4f}   (gate fitted on same train -> optimistic)")
out = ROOT / "logs" / "train_eval_details.jsonl"
out.parent.mkdir(exist_ok=True)
with out.open("w", encoding="utf-8") as f:
    for d in details:
        f.write(json.dumps(d, ensure_ascii=False, default=str) + "\n")
(ROOT / "logs" / "train_checkpoint.json").write_text(json.dumps(
    {d["id"]: {"pred": d["pred"], "kind": d["kind"], "business_id": d["business_id"]} for d in details},
    ensure_ascii=False, default=str), encoding="utf-8")
cfg = ROOT / "config"
cfg.mkdir(exist_ok=True)
if not only:
    (cfg / "gate.json").write_text(json.dumps({"min_precision": a.min_precision, "min_support": a.min_support,
                                               "kinds": gate, "train_raw_pa": raw_pa, "train_gated_pa": g_pa},
                                              ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", cfg / "gate.json")
print(f"done in {time.monotonic() - t0:.0f}s; details -> {out}")
