"""Sinh file nộp submission.jsonl cho một split (public_test / private_test).

  py pipeline\\predict.py --split C:\\Users\\PC\\Downloads\\public_test\\public_test --out submissions\\public_rule_gated.jsonl

- Chỉ đọc dữ liệu (read-only), không dùng đáp án, không gọi mạng.
- Ghi checkpoint sau mỗi doanh nghiệp -> bị ngắt giữa chừng chạy lại sẽ tiếp tục.
- config/gate.json (do evaluate_train.py sinh) quyết định loại câu nào được trả lời; còn lại abstain (0 điểm, không bị trừ).
"""
from __future__ import annotations
import argparse, collections, json, pathlib, time
from common import ROOT, read_jsonl, write_jsonl, db_for, predict_one

ap = argparse.ArgumentParser()
ap.add_argument("--split", required=True)
ap.add_argument("--out", default=str(ROOT / "submissions" / "submission.jsonl"))
ap.add_argument("--cache", default="")
ap.add_argument("--gate", default=str(ROOT / "config" / "gate.json"))
ap.add_argument("--no-gate", action="store_true")
ap.add_argument("--extra", default="", help="jsonl dự đoán bổ sung (vd từ Colab/Qwen) chỉ lấp các câu đang abstain")
ap.add_argument("--fresh", action="store_true", help="bỏ checkpoint cũ (sau khi sửa code luật)")
a = ap.parse_args()

split = pathlib.Path(a.split)
name = split.name
cache = pathlib.Path(a.cache) if a.cache else ROOT / "cache" / name
qs = read_jsonl(split / "questions.jsonl")
gate = {}
if not a.no_gate and pathlib.Path(a.gate).exists():
    gate = json.loads(pathlib.Path(a.gate).read_text(encoding="utf-8"))["kinds"]
    print("gate: allowed kinds =", sorted(k for k, v in gate.items() if v["allowed"]))
elif not a.no_gate:
    print("WARNING: chưa có config/gate.json -> chạy evaluate_train.py trước, hoặc dùng --no-gate")

ckpt_path = ROOT / "logs" / f"{name}_checkpoint.json"
ckpt_path.parent.mkdir(exist_ok=True)
if a.fresh and ckpt_path.exists():
    ckpt_path.unlink()
ckpt = json.loads(ckpt_path.read_text(encoding="utf-8")) if ckpt_path.exists() else {}
bybiz = collections.defaultdict(list)
for q in qs:
    bybiz[q["business_id"]].append(q)
t0 = time.monotonic()
for biz, bq in bybiz.items():
    if all(q["id"] in ckpt for q in bq):
        continue
    db = db_for(split, biz, cache)
    for q in bq:
        pred, kind, info = predict_one(q, db)
        ckpt[q["id"]] = {"pred": pred, "kind": kind, "info": info, "business_id": biz, "question": q["question"]}
    db.close()
    ckpt_path.write_text(json.dumps(ckpt, ensure_ascii=False), encoding="utf-8")
    print(f"{biz}: {len(bq)} questions done ({time.monotonic() - t0:.0f}s)", flush=True)

# ---- 15/11/2026: buoc SLM (Qwen3-4B qua llama.cpp) viet lai cau dang abstain/gate chan -> chay luat lai ----
# Tat: DATAMATE_LLM=0. Khong co model/binary (vd tren Windows) -> tu bo qua. Xem pipeline/llm_rewrite.py
import os  # noqa: E402
llm_gate_path = ROOT / "config" / "llm_gate.json"
llm_kinds = None
if llm_gate_path.exists():
    llm_kinds = set(json.loads(llm_gate_path.read_text(encoding="utf-8")).get("allowed_kinds", []))


def _blocked(c):
    p = c["pred"]
    return c["kind"] != "empty-business-data" and (p["type"] == "abstain" or (gate and not gate.get(c["kind"], {}).get("allowed")))


if os.environ.get("DATAMATE_LLM", "1") != "0":
    # v22: ban ghi llm cu (truoc cross_guard) -> lam lai
    need = [q for q in qs if _blocked(ckpt[q["id"]]) and (ckpt[q["id"]].get("llm") or {}).get("v") != 22]
    print("llm: cau can viet lai", len(need), flush=True)
    if need:
        try:
            from llm_rewrite import LlamaRewriter, CachedRewriter, llm_guard, cross_guard
            # DATAMATE_LLM_CACHE=<jsonl {id,p1,p2}>: dung cau viet lai da chay san tren Kaggle (Windows khong chay model)
            cpath = os.environ.get("DATAMATE_LLM_CACHE", "")
            if cpath:
                rw = CachedRewriter(cpath, os.environ.get("DATAMATE_LLM_PROMPT", "p1"))
                rw.rewrite = None
            else:
                rw = LlamaRewriter()
            if rw.ok:
                nb = collections.defaultdict(list)
                for q in need:
                    nb[q["business_id"]].append(q)
                t1 = time.monotonic()
                for biz, bq in nb.items():
                    db = db_for(split, biz, cache)
                    for q in bq:
                        new = rw.rewrite_id(q["id"]) if cpath else rw.rewrite(q["question"])
                        good, why = llm_guard(q["question"], new)
                        rec = {"rewrite": new, "why": why, "v": 22}
                        if good:
                            try:
                                pred, kind, info = predict_one(dict(q, question=new), db)
                                rec.update(pred=pred, kind=kind, info=str(info)[:300])
                                rec["xguard"] = cross_guard(q["question"], kind, db)
                            except Exception as e:
                                rec["why"] = "predict-error " + repr(e)[:100]
                                rec["xguard"] = "error"
                        ckpt[q["id"]]["llm"] = rec
                    db.close()
                    ckpt_path.write_text(json.dumps(ckpt, ensure_ascii=False), encoding="utf-8")
                    print(f"llm {biz}: {len(bq)} cau ({time.monotonic() - t1:.0f}s)", flush=True)
            rw.close()
        except Exception as e:
            print("llm: LOI, bo qua buoc model:", repr(e)[:300], flush=True)

extra = {}
if a.extra:
    extra = {r["id"]: r for r in read_jsonl(a.extra) if r.get("type") not in (None, "abstain")}

out, why = [], collections.Counter()
for q in qs:
    c = ckpt[q["id"]]
    p = c["pred"]
    if p["type"] != "abstain" and gate and not gate.get(c["kind"], {}).get("allowed"):
        p = {"id": q["id"], "type": "abstain"}
        why["gated:" + c["kind"]] += 1
    lr = c.get("llm") or {}
    if p["type"] == "abstain" and c["kind"] != "empty-business-data" and lr.get("pred") and lr["pred"].get("type") != "abstain" \
            and gate.get(lr.get("kind"), {}).get("allowed") and (llm_kinds is None or lr.get("kind") in llm_kinds) \
            and not lr.get("xguard"):
        p = dict(lr["pred"], id=q["id"])
        why["llm:" + lr["kind"]] += 1
    if p["type"] == "abstain" and q["id"] in extra:
        p = {"id": q["id"], "type": extra[q["id"]]["type"], "answer": extra[q["id"]].get("answer")}
        why["extra"] += 1
    out.append(p)

assert len(out) == len(qs) and len({p["id"] for p in out}) == len(qs)
write_jsonl(a.out, out)
types = collections.Counter(p["type"] for p in out)
print("WROTE", a.out, "rows", len(out), "types", dict(types))
print("answered", sum(p["type"] != "abstain" for p in out), "/", len(out), "| gated/extra:", dict(why))
