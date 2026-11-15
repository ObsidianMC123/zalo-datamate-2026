"""Sinh file nộp submission.jsonl cho một split (public_test / private_test).

  py pipeline\\predict.py --split C:\\Users\\PC\\Downloads\\public_test\\public_test --out submissions\\public_rule_gated.jsonl

- Chỉ đọc dữ liệu (read-only), không dùng đáp án, không gọi mạng.
- Ghi checkpoint sau mỗi doanh nghiệp -> bị ngắt giữa chừng chạy lại sẽ tiếp tục.
- config/gate.json (do evaluate_train.py sinh) quyết định loại câu nào được trả lời; còn lại abstain (0 điểm, không bị trừ).
- 15/11/2026 (v23-log, theo docs/btc/docker_guideline.txt mục 3.2/3.3):
  * --log <file>: mỗi câu MỘT dòng json {id, answer, elapsed_ms, thinking, code, inputs, output, ...}
  * submission + log được ghi NGAY sau mỗi doanh nghiệp (pha luật) và sau mỗi doanh nghiệp (pha AI),
    nên nếu bị dừng giữa chừng (quá 6 giờ) vẫn có bài đã lưu. Đáp án cuối KHÔNG đổi so với v22.
"""
from __future__ import annotations
import argparse, collections, json, os, pathlib, time
from common import ROOT, read_jsonl, write_jsonl, db_for, predict_one

ap = argparse.ArgumentParser()
ap.add_argument("--split", required=True)
ap.add_argument("--out", default=str(ROOT / "submissions" / "submission.jsonl"))
ap.add_argument("--cache", default="")
ap.add_argument("--gate", default=str(ROOT / "config" / "gate.json"))
ap.add_argument("--no-gate", action="store_true")
ap.add_argument("--extra", default="", help="jsonl dự đoán bổ sung (vd từ Colab/Qwen) chỉ lấp các câu đang abstain")
ap.add_argument("--fresh", action="store_true", help="bỏ checkpoint cũ (sau khi sửa code luật)")
ap.add_argument("--log", default="", help="file log từng câu (jsonl) theo yêu cầu BTC, vd /result/logs/questions.jsonl")
a = ap.parse_args()

T_START = time.monotonic()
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

llm_gate_path = ROOT / "config" / "llm_gate.json"
llm_kinds = None
if llm_gate_path.exists():
    llm_kinds = set(json.loads(llm_gate_path.read_text(encoding="utf-8")).get("allowed_kinds", []))

extra = {}
if a.extra:
    extra = {r["id"]: r for r in read_jsonl(a.extra) if r.get("type") not in (None, "abstain")}

ckpt_path = ROOT / "logs" / f"{name}_checkpoint.json"
ckpt_path.parent.mkdir(exist_ok=True)
if a.fresh and ckpt_path.exists():
    ckpt_path.unlink()
ckpt = json.loads(ckpt_path.read_text(encoding="utf-8")) if ckpt_path.exists() else {}
META = {"questions": len(qs), "model_load_ms": None, "model": None}

LLM_MODEL_NAME = os.path.basename(os.environ.get("DATAMATE_LLM_MODEL", "/app/models/Qwen3-4B-Q4_K_M.gguf"))
RULE_CODE = "pipeline/common.py::predict_one"


def _ms(t):
    return max(0, int(round((time.monotonic() - t) * 1000)))


def assemble():
    """Ghép đáp án cuối từ checkpoint (luật + gate + AI). Câu chưa xử lý -> abstain. Trả (out, why, src)."""
    out, why, src = [], collections.Counter(), {}
    for q in qs:
        c = ckpt.get(q["id"])
        if c is None:
            out.append({"id": q["id"], "type": "abstain"})
            src[q["id"]] = "pending"
            continue
        p = c["pred"]
        s = "rule"
        if p["type"] != "abstain" and gate and not gate.get(c["kind"], {}).get("allowed"):
            p = {"id": q["id"], "type": "abstain"}
            why["gated:" + c["kind"]] += 1
            s = "gated"
        lr = c.get("llm") or {}
        if p["type"] == "abstain" and c["kind"] != "empty-business-data" and lr.get("pred") and lr["pred"].get("type") != "abstain" \
                and gate.get(lr.get("kind"), {}).get("allowed") and (llm_kinds is None or lr.get("kind") in llm_kinds) \
                and not lr.get("xguard"):
            p = dict(lr["pred"], id=q["id"])
            why["llm:" + lr["kind"]] += 1
            s = "llm"
        if p["type"] == "abstain" and q["id"] in extra:
            p = {"id": q["id"], "type": extra[q["id"]]["type"], "answer": extra[q["id"]].get("answer")}
            why["extra"] += 1
            s = "extra"
        out.append(p)
        src[q["id"]] = s if p["type"] != "abstain" else ("abstain-" + s)
    return out, why, src


def _jsonable(x):
    try:
        json.dumps(x, ensure_ascii=False, allow_nan=False)
        return x
    except Exception:
        return str(x)


def log_record(q, p, s):
    c = ckpt.get(q["id"]) or {}
    lr = c.get("llm") or {}
    ans = {"type": p["type"]}
    if "answer" in p:
        ans["answer"] = p["answer"]
    if "reason" in p:
        ans["reason"] = p["reason"]
    biz_dir = str(split / "data" / q["business_id"])
    rule_call = {"code": RULE_CODE,
                 "inputs": {"question": q["question"], "as_of_date": q["as_of_date"], "business_dir": biz_dir},
                 "output": {"pred": _jsonable(c.get("pred")), "kind": c.get("kind"), "detail": _jsonable(c.get("info"))}}
    calls = [rule_call]
    model_calls, thinking = [], None
    if lr:
        model_calls.append({"model": LLM_MODEL_NAME, "runtime": "llama.cpp llama-server (greedy: temperature 0, top_k 1, seed 0)",
                            "prompt": lr.get("prompt"), "input": q["question"], "raw_output": lr.get("raw"),
                            "parsed_rewrite": lr.get("rewrite"), "guard": lr.get("why")})
        if lr.get("reasoning"):
            thinking = [lr["reasoning"]]
        if "pred" in lr or "kind" in lr:
            calls.append({"code": RULE_CODE,
                          "inputs": {"question": lr.get("rewrite"), "as_of_date": q["as_of_date"], "business_dir": biz_dir},
                          "output": {"pred": _jsonable(lr.get("pred")), "kind": lr.get("kind"), "detail": _jsonable(lr.get("info"))},
                          "cross_guard": lr.get("xguard")})
    used = calls[-1] if s == "llm" else calls[0]
    elapsed = int(c.get("load_ms", 0)) + int(c.get("ms", 0)) + int(lr.get("ms", 0) if lr else 0)
    return {"id": q["id"], "answer": ans, "elapsed_ms": max(0, elapsed), "thinking": thinking,
            "code": used["code"], "inputs": used["inputs"], "output": used["output"],
            "source": s, "business_id": q["business_id"], "question": q["question"],
            "timing_ms": {"data_load_share": int(c.get("load_ms", 0)), "rules": int(c.get("ms", 0)),
                          "model_and_rerun": int(lr.get("ms", 0)) if lr else 0},
            "calls": calls, "model_calls": model_calls}


def write_outputs(stage):
    out, why, src = assemble()
    write_jsonl(a.out, out)
    if a.log:
        write_jsonl(a.log, [log_record(q, p, src[q["id"]]) for q, p in zip(qs, out)])
        meta = dict(META, stage=stage, elapsed_total_ms=_ms(T_START),
                    answered=sum(p["type"] != "abstain" for p in out), sources=dict(collections.Counter(src.values())))
        pathlib.Path(a.log).with_name("run_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return out, why


bybiz = collections.defaultdict(list)
for q in qs:
    bybiz[q["business_id"]].append(q)
t0 = time.monotonic()
for biz, bq in bybiz.items():
    if all(q["id"] in ckpt for q in bq):
        continue
    tl = time.monotonic()
    db = db_for(split, biz, cache)
    load_share = _ms(tl) // max(1, len(bq))  # thoi gian doc du lieu doanh nghiep chia deu cho cac cau cua no
    for q in bq:
        tq = time.monotonic()
        pred, kind, info = predict_one(q, db)
        ckpt[q["id"]] = {"pred": pred, "kind": kind, "info": info, "business_id": biz, "question": q["question"],
                         "ms": _ms(tq), "load_ms": load_share}
    db.close()
    ckpt_path.write_text(json.dumps(ckpt, ensure_ascii=False), encoding="utf-8")
    write_outputs("rules")
    print(f"{biz}: {len(bq)} questions done ({time.monotonic() - t0:.0f}s)", flush=True)

# ---- 15/11/2026: buoc SLM (Qwen3-4B qua llama.cpp) viet lai cau dang abstain/gate chan -> chay luat lai ----
# Tat: DATAMATE_LLM=0. Khong co model/binary (vd tren Windows) -> tu bo qua. Xem pipeline/llm_rewrite.py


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
            pname = os.environ.get("DATAMATE_LLM_PROMPT", "p1")
            tm = time.monotonic()
            if cpath:
                rw = CachedRewriter(cpath, pname)
                rw.rewrite = None
            else:
                rw = LlamaRewriter()
            META["model_load_ms"] = _ms(tm)
            META["model"] = LLM_MODEL_NAME if rw.ok else None
            print(f"llm: nap model {META['model_load_ms']} ms ok={rw.ok}", flush=True)
            if rw.ok:
                nb = collections.defaultdict(list)
                for q in need:
                    nb[q["business_id"]].append(q)
                t1 = time.monotonic()
                for biz, bq in nb.items():
                    db = db_for(split, biz, cache)
                    for q in bq:
                        tq = time.monotonic()
                        new = rw.rewrite_id(q["id"]) if cpath else rw.rewrite(q["question"])
                        good, why = llm_guard(q["question"], new)
                        rec = {"rewrite": new, "why": why, "v": 22, "prompt": pname,
                               "raw": getattr(rw, "last_raw", None), "reasoning": getattr(rw, "last_reasoning", None)}
                        if good:
                            try:
                                pred, kind, info = predict_one(dict(q, question=new), db)
                                rec.update(pred=pred, kind=kind, info=str(info)[:300])
                                rec["xguard"] = cross_guard(q["question"], kind, db)
                            except Exception as e:
                                rec["why"] = "predict-error " + repr(e)[:100]
                                rec["xguard"] = "error"
                        rec["ms"] = _ms(tq)
                        ckpt[q["id"]]["llm"] = rec
                    db.close()
                    ckpt_path.write_text(json.dumps(ckpt, ensure_ascii=False), encoding="utf-8")
                    write_outputs("llm")
                    print(f"llm {biz}: {len(bq)} cau ({time.monotonic() - t1:.0f}s)", flush=True)
            rw.close()
        except Exception as e:
            print("llm: LOI, bo qua buoc model:", repr(e)[:300], flush=True)

out, why = write_outputs("final")
assert len(out) == len(qs) and len({p["id"] for p in out}) == len(qs)
types = collections.Counter(p["type"] for p in out)
print("WROTE", a.out, "rows", len(out), "types", dict(types))
print("answered", sum(p["type"] != "abstain" for p in out), "/", len(out), "| gated/extra:", dict(why))
if a.log:
    print("LOG", a.log, "rows", len(out))
