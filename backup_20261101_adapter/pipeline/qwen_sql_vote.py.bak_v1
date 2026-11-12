"""Qwen text-to-SQL + bỏ phiếu (self-consistency) cho các câu pipeline luật đang bỏ qua.

Chạy trên Colab T4. Mỗi câu: Qwen sinh K câu SQL (sampling) trên SQLite đã chuẩn hoá -> chạy từng SQL
-> gom đáp án giống nhau -> 'agree' = số phiếu của đáp án thắng / K. LLM không tự bịa số: số luôn do SQLite tính.
Trên TRAIN (có đáp án) in bảng precision theo ngưỡng agree để chọn ngưỡng an toàn cho PUBLIC.

  python pipeline/qwen_sql_vote.py --questions splits/train/questions.jsonl --answers splits/train/answers.jsonl \
      --cache cache/train --ckpt logs/train_checkpoint.json --limit 200 --out /content/vote_train.jsonl
  python pipeline/qwen_sql_vote.py --questions splits/public_test/questions.jsonl --cache cache/public_test \
      --all --out /content/vote_public.jsonl
Backend: vllm (nhanh, mặc định) -> tự lùi về transformers 4-bit nếu không import được vllm. --backend dummy để test trên laptop.
"""
from __future__ import annotations
import argparse, calendar, collections, datetime as dt, json, pathlib, random, re, sqlite3, sys, time, unicodedata

TYPES = ("number", "percent", "date", "string", "list", "table", "boolean", "skip")

SYSTEM = """Bạn là chuyên gia SQLite cho cửa hàng bán lẻ Việt Nam. Viết MỘT câu SELECT trả lời câu hỏi.
Quy ước BẮT BUỘC:
- Đơn hợp lệ: orders.status='valid'. Đơn huỷ: orders.status='cancel'. Mọi số liệu bán hàng chỉ tính đơn hợp lệ trừ khi hỏi về huỷ.
- Doanh thu cửa hàng = SUM(orders.revenue). Doanh thu theo mặt hàng/nhóm hàng = SUM(order_lines.amount) (JOIN orders hợp lệ).
- Số lượng bán = SUM(order_lines.base_quantity). Số đơn = COUNT(DISTINCT orders.id).
- Ngày dạng 'YYYY-MM-DD' trong orders.order_date. Dùng đúng khoảng ngày trong phần THỜI GIAN bên dưới.
- Tỉ lệ/phần trăm: trả số 0-100, ROUND(...,2). Tiền và trung bình: ROUND(...,2).
- Xếp hạng khách: bỏ khách rỗng/NULL và khách lẻ ('lẻ','kl','khách lẻ','vãng lai').
- Hỏi 1 thứ (ai/món nào/ngày nào) -> SELECT 1 cột, LIMIT 1. Hỏi top N -> 1 cột, ORDER BY, LIMIT N.
- Tên món/khách/nhóm phải copy ĐÚNG giá trị có trong dữ liệu được liệt kê.
- 'hôm nay/hnay/hum nay' = đúng 1 ngày as_of_date. Tăng/giảm bao nhiêu % = ROUND(100.0*(kỳ_này-kỳ_trước)/kỳ_trước,2).
- Dữ liệu KHÔNG có giờ: hỏi theo ca/giờ/khung giờ -> skip. Hỏi nợ/trả nợ mà bảng payments RỖNG -> skip.
- Nếu câu hỏi cần dữ liệu KHÔNG có trong schema (nhập hàng, giá vốn, lợi nhuận, tồn kho, nhân viên, hạn dùng, giao hàng...) -> type "skip", sql null.
Chỉ xuất JSON một dòng: {"type": "number|percent|date|string|list|table|boolean|skip", "sql": "SELECT ..."}"""


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d")
    return re.sub(r"\s+", " ", re.sub(r"[^\w%/]+", " ", s)).strip()


def read_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def write_jsonl(p, rows):
    with open(p, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")


# ---------------- scorer (giống pipeline/common.py) ----------------
def _nstr(s):
    s = unicodedata.normalize("NFC", str(s)).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s)).strip()


def _eq(p, r):
    if isinstance(r, bool) or isinstance(p, bool):
        return p is r or p == r
    if isinstance(r, (int, float)):
        try:
            return abs(round(float(p), 2) - round(float(r), 2)) < 1e-6
        except (TypeError, ValueError):
            return False
    return _nstr(p) == _nstr(r)


def score(pred, gold):
    t = pred.get("type")
    if t == "abstain":
        return "abstain"
    if t != gold.get("type"):
        return "wrong"
    p, r, alias = pred.get("answer"), gold.get("answer"), gold.get("alias") or []
    if t in ("number", "percent", "date", "boolean"):
        return "correct" if _eq(p, r) else "wrong"
    if t == "string":
        flat = [a for a in alias if not isinstance(a, list)] + [x for a in alias if isinstance(a, list) for x in a]
        return "correct" if _eq(p, r) or any(_eq(p, a) for a in flat) else "wrong"
    if t == "list":
        if not (isinstance(p, list) and isinstance(r, list) and len(p) == len(r)):
            return "wrong"
        for i, (a, b) in enumerate(zip(p, r)):
            alts = alias[i] if i < len(alias) and isinstance(alias[i], list) else []
            if not (_eq(a, b) or any(_eq(a, x) for x in alts)):
                return "wrong"
        return "correct"
    if t == "table":
        try:
            f = lambda rows: sorted(tuple(_nstr(c) if not isinstance(c, (int, float)) else round(float(c), 2) for c in row) for row in rows)  # noqa
            return "correct" if f(p["rows"]) == f(r["rows"]) else "wrong"
        except Exception:
            return "wrong"
    return "wrong"


# ---------------- schema + thời gian cho prompt ----------------
SCHEMA_CACHE = {}


def schema_text(db, biz):
    if biz in SCHEMA_CACHE:
        return SCHEMA_CACHE[biz]
    out = []
    for name, sql in db.execute("SELECT name, sql FROM sqlite_master WHERE type='table'"):
        n = db.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        if n == 0:
            out.append(f"-- bảng {name}: RỖNG, không dùng")
            continue
        out.append(re.sub(r"\s+", " ", sql) + f"  -- {n} dòng")
        cols = [r[1] for r in db.execute(f"PRAGMA table_info({name})")]
        for c in cols:
            if c in ("id", "order_id", "sku", "name", "product", "customer", "customer_code", "order_date", "payment_date"):
                continue
            vals = db.execute(f"SELECT {c}, COUNT(*) FROM {name} GROUP BY {c} ORDER BY 2 DESC LIMIT 16").fetchall()
            if vals and all(isinstance(v[0], (str, type(None))) for v in vals):
                d = db.execute(f"SELECT COUNT(DISTINCT {c}) FROM {name}").fetchone()[0]
                if d <= 40:
                    out.append(f"   {name}.{c} các giá trị: " + ", ".join(repr(v[0]) for v in vals))
    try:
        a, b = db.execute("SELECT MIN(order_date), MAX(order_date) FROM orders").fetchone()
        out.append(f"-- dữ liệu đơn từ {a} đến {b}")
    except Exception:
        pass
    SCHEMA_CACHE[biz] = "\n".join(out)
    return SCHEMA_CACHE[biz]


NAME_CACHE = {}


def names(db, biz, kind):
    key = (biz, kind)
    if key not in NAME_CACHE:
        sqls = {"product": ["SELECT DISTINCT name FROM products", "SELECT DISTINCT product FROM order_lines"],
                "customer": ["SELECT DISTINCT name FROM customers", "SELECT DISTINCT customer FROM orders"],
                "group": ["SELECT DISTINCT product_group FROM products"]}[kind]
        vals = set()
        for s in sqls:
            try:
                vals |= {r[0] for r in db.execute(s + " LIMIT 5000") if r[0]}
            except Exception:
                pass
        NAME_CACHE[key] = sorted(vals)
    return NAME_CACHE[key]


def relevant(question, items, k, min_score=0.3):
    qt = set(norm(question).split())
    sc = []
    for it in items:
        t = set(norm(it).split())
        if t:
            sc.append((len(qt & t) / len(t), it))
    sc.sort(key=lambda x: -x[0])
    return [it for s, it in sc[:k] if s >= min_score]


def time_hints(asof):
    d = dt.date.fromisoformat(asof)
    pm_y, pm_m = (d.year - 1, 12) if d.month == 1 else (d.year, d.month - 1)
    pm_end = dt.date(pm_y, pm_m, calendar.monthrange(pm_y, pm_m)[1])
    wk = d - dt.timedelta(days=d.weekday())
    return "\n".join([
        f"hôm nay = {d}", f"hôm qua = {d - dt.timedelta(days=1)}",
        f"tháng này = {d.replace(day=1)} .. {d}", f"tháng trước = {dt.date(pm_y, pm_m, 1)} .. {pm_end}",
        f"tuần này = {wk} .. {d}", f"tuần trước = {wk - dt.timedelta(days=7)} .. {wk - dt.timedelta(days=1)}",
        f"7 ngày gần nhất = {d - dt.timedelta(days=6)} .. {d}", f"30 ngày gần nhất = {d - dt.timedelta(days=29)} .. {d}",
        f"năm nay = {d.replace(month=1, day=1)} .. {d}",
        "'tháng M' không ghi năm = tháng M gần nhất không sau hôm nay"])


def build_prompt(q, db):
    biz = q["business_id"]
    parts = ["SCHEMA:\n" + schema_text(db, biz)]
    for kind, k, ms in (("product", 25, 0.3), ("customer", 8, 0.67), ("group", 30, 0.3)):
        r = relevant(q["question"], names(db, biz, kind), k, ms)
        if r:
            parts.append(f"{kind} có thể liên quan: " + ", ".join(repr(x) for x in r))
    parts.append("THỜI GIAN (as_of_date = hôm nay):\n" + time_hints(q["as_of_date"]))
    parts.append("CÂU HỎI: " + q["question"])
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n\n".join(parts)}]


# ---------------- chạy SQL -> đáp án ----------------
def run_sql(db, sql, seconds=4):
    st = time.monotonic()
    db.set_progress_handler(lambda: 1 if time.monotonic() - st > seconds else 0, 10000)
    try:
        cur = db.execute(sql)
        return cur.fetchmany(60), [d[0] for d in cur.description], None
    except Exception as ex:
        return None, None, str(ex)[:100]
    finally:
        db.set_progress_handler(None, 0)


def _num(v):
    r = round(float(v), 2)
    return int(r) if r.is_integer() else r


def parse(raw):
    raw = (raw or "").split("</think>")[-1]
    m = re.search(r"\{[\s\S]*\}", raw)
    if not m:
        return None, None
    try:
        o = json.loads(m.group())
    except Exception:
        t = re.search(r'"type"\s*:\s*"(\w+)"', m.group())
        s = re.search(r'"sql"\s*:\s*"([\s\S]*?)"\s*}', m.group())
        if not t:
            return None, None
        o = {"type": t.group(1), "sql": s.group(1).replace('\\"', '"').replace("\\n", " ") if s else None}
    return o.get("type"), o.get("sql")


def to_answer(typ, sql, db):
    """-> (type, answer) hoặc None nếu không dùng được."""
    if typ not in TYPES or typ == "skip" or not isinstance(sql, str):
        return None
    if not re.match(r"^\s*(SELECT|WITH)\b", sql, re.I) or ";" in sql.strip().rstrip(";"):
        return None
    rows, cols, err = run_sql(db, sql.strip().rstrip(";"))
    if err or not rows:
        return None
    if typ == "table":
        return "table", {"columns": cols, "rows": [[(_num(c) if isinstance(c, (int, float)) else c) for c in r] for r in rows]}
    if typ == "list":
        vals = [r[0] for r in rows if r[0] is not None]
        if any(isinstance(v, str) and _walkin(v) for v in vals):
            return None
        return ("list", [(_num(v) if isinstance(v, (int, float)) else v) for v in vals]) if vals else None
    v = rows[0][0]
    if v is None or len(rows) > 1 and typ in ("number", "percent"):
        return None
    if typ in ("number", "percent"):
        return (typ, _num(v)) if isinstance(v, (int, float)) else None
    if typ == "boolean":
        if isinstance(v, (int, float)):
            return "boolean", bool(v)
        return ("boolean", norm(v) in ("true", "co", "yes", "1")) if isinstance(v, str) else None
    if typ == "date":
        return ("date", v[:10]) if isinstance(v, str) and re.match(r"20\d\d-\d\d-\d\d", v) else None
    return ("string", str(v)) if not _walkin(v) else None


WALKIN = {"le", "kl", "khach le", "vang lai", "khach vang lai", "", "none", "null"}


def _walkin(v):
    return norm(v) in WALKIN


def vote(cands):
    keys = collections.Counter()
    first = {}
    for c in cands:
        if c is None:
            continue
        k = json.dumps([c[0], c[1]], ensure_ascii=False, sort_keys=True, default=str)
        keys[k] += 1
        first.setdefault(k, c)
    if not keys:
        return None, 0
    k, n = keys.most_common(1)[0]
    return first[k], n


# ---------------- backends ----------------
def make_backend(a):
    if a.backend == "dummy":
        def gen(batch):
            return [['{"type":"number","sql":"SELECT COUNT(*) FROM orders WHERE status=\'valid\'"}'] * a.k for _ in batch]
        return gen
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.model)

    def prompt_of(msgs):
        kw = {"enable_thinking": bool(a.think)} if "qwen3" in a.model.lower() else {}
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **kw)
    if a.backend in ("auto", "vllm"):
        try:
            from vllm import LLM, SamplingParams
            llm = LLM(model=a.model, dtype="half", max_model_len=a.max_len, gpu_memory_utilization=0.88,
                      enforce_eager=False, seed=0)
            sp = SamplingParams(n=a.k, temperature=a.temp, top_p=0.95, max_tokens=a.max_new, seed=0)
            print("BACKEND vllm", a.model, flush=True)

            def gen(batch):
                outs = llm.generate([prompt_of(m) for m in batch], sp, use_tqdm=False)
                return [[c.text for c in o.outputs] for o in outs]
            return gen
        except Exception as ex:  # noqa
            if a.backend == "vllm":
                raise
            print("vllm không dùng được -> transformers 4-bit:", repr(ex)[:200], flush=True)
    import torch
    from transformers import AutoModelForCausalLM, BitsAndBytesConfig
    model = AutoModelForCausalLM.from_pretrained(
        a.model, device_map="auto", torch_dtype=torch.float16,
        quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                               bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16))
    model.eval()
    print("BACKEND transformers-4bit", a.model, flush=True)

    def gen(batch):
        res = []
        for m in batch:
            enc = tok(prompt_of(m), return_tensors="pt").to(model.device)
            with torch.inference_mode():
                g = model.generate(**enc, max_new_tokens=320, do_sample=True, temperature=a.temp, top_p=0.95,
                                   num_return_sequences=a.k, pad_token_id=tok.eos_token_id)
            res.append([tok.decode(x[enc["input_ids"].shape[1]:], skip_special_tokens=True) for x in g])
        return res
    return gen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", required=True)
    ap.add_argument("--answers", default="")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--ckpt", default="", help="chỉ làm câu mà checkpoint luật đang abstain")
    ap.add_argument("--all", action="store_true", help="làm mọi câu (bỏ qua ckpt)")
    ap.add_argument("--answered", action="store_true", help="làm các câu luật ĐÃ trả lời (để đo: Qwen đồng ý với luật thì luật đúng bao nhiêu phần trăm)")
    ap.add_argument("--exclude-biz", default="biz_129")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="Qwen/Qwen3-4B")
    ap.add_argument("--backend", default="auto", choices=["auto", "vllm", "hf", "dummy"])
    ap.add_argument("--k", type=int, default=6)
    ap.add_argument("--temp", type=float, default=0.7)
    ap.add_argument("--max-len", type=int, default=6144)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--think", action="store_true", help="Qwen3 thinking mode (chậm hơn, chính xác hơn)")
    ap.add_argument("--max-new", type=int, default=320)
    a = ap.parse_args()

    qs = read_jsonl(a.questions)
    gold = {g["id"]: g for g in read_jsonl(a.answers)} if a.answers else {}
    ex = set(filter(None, a.exclude_biz.split(","))) if gold else set()
    ck = json.loads(pathlib.Path(a.ckpt).read_text(encoding="utf-8")) if a.ckpt else {}
    if a.ckpt and not a.all:
        want_abstain = not a.answered
        qs = [q for q in qs if q["id"] in ck and (ck[q["id"]]["pred"]["type"] == "abstain") == want_abstain
              and ck[q["id"]].get("kind") != "empty-business-data"]
    qs = [q for q in qs if q["business_id"] not in ex]
    if a.limit:
        random.Random(a.seed).shuffle(qs)
        qs = qs[:a.limit]
    print("QUESTIONS", len(qs), flush=True)
    dbs = {}

    def db_of(biz):
        if biz not in dbs:
            dbs[biz] = sqlite3.connect("file:" + str(pathlib.Path(a.cache) / f"{biz}.sqlite") + "?mode=ro", uri=True)
        return dbs[biz]

    gen = make_backend(a)
    rows, t0 = [], time.monotonic()
    for s in range(0, len(qs), a.batch):
        chunk = qs[s:s + a.batch]
        outs = gen([build_prompt(q, db_of(q["business_id"])) for q in chunk])
        for q, texts in zip(chunk, outs):
            db = db_of(q["business_id"])
            parsed = [parse(t) for t in texts]
            cands = [to_answer(t, sq, db) for t, sq in parsed]
            win, n = vote(cands)
            nskip = sum(1 for t, _ in parsed if t == "skip")
            r = {"id": q["id"], "business_id": q["business_id"], "question": q["question"],
                 "agree": round(n / a.k, 3), "skip": round(nskip / a.k, 3),
                 "pred": {"id": q["id"], "type": win[0], "answer": win[1]} if win else {"id": q["id"], "type": "abstain"},
                 "sqls": [sq for _, sq in parsed][:3]}
            if ck and q["id"] in ck and ck[q["id"]]["pred"]["type"] != "abstain":
                rp = ck[q["id"]]["pred"]
                r["rule"] = rp
                r["same_as_rule"] = r["pred"]["type"] != "abstain" and score(r["pred"], dict(rp, alias=[])) == "correct"
                if gold:
                    r["rule_status"] = score(rp, gold[q["id"]])
            if gold:
                r["status"] = score(r["pred"], gold[q["id"]])
                r["gold"] = gold[q["id"]]
            rows.append(r)
        write_jsonl(a.out, rows)
        print(f"[{len(rows)}/{len(qs)}] {time.monotonic() - t0:.0f}s", flush=True)
    write_jsonl(a.out, rows)
    if gold:
        report(rows, len(qs))
    print("DONE", a.out, len(rows), f"{time.monotonic() - t0:.0f}s", flush=True)


def report(rows, n):
    print("\nNGƯỠNG agree -> đúng / sai / precision / lời PA (trên số câu đã chạy)")
    for th in (0.34, 0.5, 0.67, 0.84, 1.0):
        c = sum(1 for r in rows if r["agree"] >= th - 1e-9 and r["status"] == "correct")
        w = sum(1 for r in rows if r["agree"] >= th - 1e-9 and r["status"] == "wrong")
        print(f"  agree>={th:.2f}: {c:4d} đúng {w:4d} sai  prec={c / max(c + w, 1):.3f}  net={c - w:+d}")
    by = collections.defaultdict(collections.Counter)
    for r in rows:
        if r["agree"] >= 0.67:
            by[r["pred"]["type"]][r["status"]] += 1
    print("THEO TYPE (agree>=0.67):", {k: dict(v) for k, v in by.items()})
    ruled = [r for r in rows if "rule_status" in r]
    if ruled:
        print("\nCÂU LUẬT ĐÃ TRẢ LỜI: luật đúng/sai khi Qwen ĐỒNG Ý vs KHÔNG đồng ý")
        for name, grp in (("dong-y", [r for r in ruled if r["same_as_rule"]]),
                          ("khong-dong-y", [r for r in ruled if not r["same_as_rule"]])):
            c = collections.Counter(r["rule_status"] for r in grp)
            print(f"  {name:13s} n={len(grp):4d} luật đúng={c['correct']:4d} sai={c['wrong']:4d}")


if __name__ == "__main__":
    sys.exit(main())
