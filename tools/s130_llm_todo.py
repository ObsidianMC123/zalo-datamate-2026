"""15/11/2026: lap danh sach cau dang abstain (train v16 full + public v20) de Qwen viet lai tren Kaggle.
  py -X utf8 tools\\s130_llm_todo.py  -> kaggle\\llm_todo.jsonl
Train: lay cau v16 abstain/gated (tru empty-business-data). Public: checkpoint v20 abstain/gated.
"""
import json, collections, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
gate = json.loads((ROOT / "config" / "gate.json").read_text(encoding="utf-8"))["kinds"]
ok = lambda kind: gate.get(kind, {}).get("allowed")
out, st = [], collections.Counter()
for l in open(ROOT / "logs" / "v16_train.jsonl", encoding="utf-8"):
    r = json.loads(l)
    st[r["status"]] += 1
    if r["kind"] == "empty-business-data":
        continue
    if r["pred"]["type"] == "abstain" or not ok(r["kind"]):
        out.append({"split": "train", "id": r["id"], "business_id": r["business_id"], "question": r["question"], "kind0": r["kind"]})
print("train status", dict(st))
d = json.loads((ROOT / "logs" / "public_test_checkpoint_v20.json").read_text(encoding="utf-8"))
kc = collections.Counter()
for k, v in d.items():
    if v["kind"] == "empty-business-data":
        continue
    if v["pred"]["type"] == "abstain" or not ok(v["kind"]):
        out.append({"split": "public", "id": k, "business_id": v["business_id"], "question": v["question"], "kind0": v["kind"]})
        kc[v["kind"]] += 1
print("public todo", sum(kc.values()), kc.most_common(15))
print("train todo", sum(1 for o in out if o["split"] == "train"))
p = ROOT / "kaggle" / "llm_todo.jsonl"
p.write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in out), encoding="utf-8")
print("wrote", p, len(out))
