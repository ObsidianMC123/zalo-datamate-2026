"""Chạy trên Google Colab (Tesla T4). Qwen3-4B 4-bit CHỈ dùng để chuẩn hoá câu hỏi tiếng Việt
(sửa không dấu, viết tắt, teencode) -> rule planner sinh SQL -> SQLite tính số. LLM không bao giờ tự bịa số.

Chỉ xử lý các câu mà pipeline luật đang abstain. Câu trả lời chỉ được nhận khi:
  guard() ok (không đổi năm/ngày/size/hôm qua) VÀ kind nằm trong config/gate.json (allowed).

  python pipeline/qwen_rewrite.py --questions <questions.jsonl> --cache cache/public_test \
         --ckpt logs/public_test_checkpoint.json --out qwen_extra_public.jsonl
  # đo an toàn trên train (có đáp án):
  python pipeline/qwen_rewrite.py --questions <train>/questions.jsonl --answers <train>/answers.jsonl \
         --cache cache/train --ckpt logs/train_checkpoint.json --out qwen_extra_train.jsonl --limit 150
"""
from __future__ import annotations
import argparse, collections, json, pathlib, re, sqlite3, time, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import ROOT, read_jsonl, write_jsonl, predict_one, score, norm

SYSTEM = """Bạn là bộ chuẩn hoá câu hỏi tiếng Việt thành câu tiếng Việt rõ nghĩa để tra cứu dữ liệu bán hàng.
Chỉ trả JSON: {"question":"..."}.
KHÔNG TRẢ SQL, KHÔNG TRẢ SỐ LIỆU HAY ĐÁP ÁN.
Giữ NGUYÊN số lượng, tên món, tên khách, ngày/tháng/năm, loại thanh toán và ý định.
Chỉ sửa chính tả, thêm dấu, viết tắt, tiếng lóng, cấu trúc ngữ pháp.
Nếu câu hỏi là 'hôm qua' hay 'bữa qua', giữ nguyên 'hôm qua' (không tự tính ngày).
Nếu nhắc 'size M/L', giữ nguyên size. Nếu yêu cầu cộng tất cả món, giữ yêu cầu đó.
Nếu xếp hạng khách, diễn đạt thành 'top N khách mua nhiều tiền nhất tháng ...'.
Nếu hỏi tiền cửa hàng bán được, dùng từ 'doanh thu'; KHÔNG sửa thành tiền đã thu.
Nếu không hiểu, trả {"question":null}.
Ví dụ:
USER: "hom qua ban dc bnhiu tien"
OUTPUT: {"question":"Doanh thu hôm qua của cửa hàng là bao nhiêu?"}
USER: "bua qua co bn don"
OUTPUT: {"question":"Hôm qua có bao nhiêu đơn hàng hợp lệ?"}
USER: "thang 9/2025 top 5 khach mua nhieu tien"
OUTPUT: {"question":"Top 5 khách mua nhiều tiền nhất tháng 9/2025 là ai?"}
"""


def guard(original, rewritten):
    if not isinstance(rewritten, str) or not (6 <= len(rewritten) <= 450):
        return False, "bad-rewrite"
    old, new = norm(original), norm(rewritten)
    if set(re.findall(r"\b20\d\d\b", old)) != set(re.findall(r"\b20\d\d\b", new)):
        return False, "changed-year"
    if set(re.findall(r"\b\d+\b", old)) - set(re.findall(r"\b\d+\b", new)):
        return False, "dropped-number"
    if any(x in old for x in ("hom qua", "bua qua", "hqua")) and not any(x in new for x in ("hom qua", "bua qua")):
        return False, "lost-yesterday"
    if re.findall(r"\bsize\s*([ml])\b", old) != re.findall(r"\bsize\s*([ml])\b", new):
        return False, "changed-size"
    return True, "ok"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", required=True)
    ap.add_argument("--answers", default="")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--ckpt", required=True, help="checkpoint của predict.py để biết câu nào đang abstain")
    ap.add_argument("--gate", default=str(ROOT / "config" / "gate.json"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default="Qwen/Qwen3-4B")
    ap.add_argument("--dry-run", action="store_true", help="không load model, rewrite = câu gốc (test đường ống trên laptop)")
    a = ap.parse_args()
    if a.dry_run:
        rewrite = lambda text: text  # noqa: E731
    else:
        rewrite = load_model(a.model)
    run(a, rewrite)


def load_model(model_id):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    tok = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(
        model_id, device_map="auto", torch_dtype=torch.float16,
        quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                               bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16))
    model.eval()

    def rewrite(text):
        msgs = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": "Chuẩn hoá câu hỏi sau (không trả lời): " + text}]
        enc = tok.apply_chat_template(msgs, add_generation_prompt=True, enable_thinking=False,
                                      return_tensors="pt", return_dict=True).to(model.device)
        with torch.inference_mode():
            g = model.generate(**enc, max_new_tokens=120, do_sample=False, pad_token_id=tok.eos_token_id)
        out = tok.decode(g[0, enc["input_ids"].shape[1]:], skip_special_tokens=True)
        m = re.search(r"\{[\s\S]*\}", out)
        try:
            return json.loads(m.group()).get("question") if m else None
        except Exception:
            return None
    return rewrite


def run(a, rewrite):
    gate = json.loads(pathlib.Path(a.gate).read_text(encoding="utf-8"))["kinds"]
    ckpt = json.loads(pathlib.Path(a.ckpt).read_text(encoding="utf-8"))
    gold = {g["id"]: g for g in read_jsonl(a.answers)} if a.answers else {}
    todo = [q for q in read_jsonl(a.questions)
            if q["id"] in ckpt and (ckpt[q["id"]]["pred"]["type"] == "abstain"
                                    or not gate.get(ckpt[q["id"]]["kind"], {}).get("allowed"))
            and ckpt[q["id"]]["kind"] != "empty-business-data"]
    if a.limit:
        todo = todo[:a.limit]
    print("questions to rewrite:", len(todo), flush=True)
    dbs, extra, stats = {}, [], collections.Counter()
    for i, q in enumerate(todo, 1):
        t = time.monotonic()
        biz = q["business_id"]
        if biz not in dbs:
            dbs[biz] = sqlite3.connect("file:" + str(pathlib.Path(a.cache) / f"{biz}.sqlite") + "?mode=ro", uri=True)
        new = rewrite(q["question"])
        ok, why = guard(q["question"], new)
        status = why
        if ok:
            pred, kind, _ = predict_one(dict(q, question=new), dbs[biz])
            if pred["type"] != "abstain" and gate.get(kind, {}).get("allowed"):
                extra.append(pred)
                status = "answered:" + kind
                if gold:
                    status += ":" + score(pred, gold[q["id"]])
            else:
                status = "still-abstain:" + str(kind)
        stats[status.split(":")[0] + (":" + status.split(":")[-1] if gold and status.startswith("answered") else "")] += 1
        print(f"[{i}/{len(todo)}] {status} | {q['question']} -> {new} ({time.monotonic() - t:.1f}s)", flush=True)
        if i % 20 == 0:
            write_jsonl(a.out, extra)
    write_jsonl(a.out, extra)
    print("DONE", a.out, "added", len(extra), dict(stats))


if __name__ == "__main__":
    main()
