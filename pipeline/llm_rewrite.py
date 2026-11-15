"""15/11/2026: buoc SLM cua bai nop — Qwen3-4B (Q4_K_M GGUF, 4B tham so <= 15B) qua llama.cpp llama-server.
Model CHI viet lai cau hoi dang bi luat bo trong (abstain / gate chan) thanh cau chuan; luat + SQLite van tinh so.
Cau viet lai chi duoc nhan khi qua llm_guard() (khong doi/bo/them so, giu moc thoi gian, giu %) VA luat tra loi
duoc voi kind nam trong gate (va trong config/llm_gate.json neu co).
Khong co binary/model, hoac DATAMATE_LLM=0 -> bo qua, bai nop = luat thuan (khong bao gio lam sap predict).

Bien moi truong (mac dinh theo Docker):
  DATAMATE_LLM=0           tat han buoc nay
  DATAMATE_LLM_BIN         /app/llama/llama-server
  DATAMATE_LLM_MODEL       /app/models/Qwen3-4B-Q4_K_M.gguf
  DATAMATE_LLM_NGL         99 (so layer len GPU; 0 = CPU)
  DATAMATE_LLM_PROMPT      p2
"""
from __future__ import annotations
import glob, json, os, re, subprocess, time, urllib.request
from llm_prompts import SYS_P1, SYS_P2

try:
    from common import norm
except Exception:  # pragma: no cover
    from datamate_rule_planner import norm

PROMPTS = {"p1": SYS_P1, "p2": SYS_P2}
_REL = ("hom nay", "hnay", "hom qua", "hqua", "bua qua", "bua nay", "thang nay", "thang ni", "thang truoc", "thang roi",
        "tuan nay", "tuan ni", "tuan truoc", "tuan roi", "nam nay", "nam ngoai", "nam truoc", "quy nay", "quy truoc",
        "gan nhat", "gan day", "vua qua", "toi nay", "sang nay", "hien tai", "bay gio", "hom kia")
_PCT = ("%", "phan tram", "ti le", "ty le", "ti trong", "ty trong", "chiem")


def parse_output(raw):
    """Lay {"question": ...} tu output model. Tra None neu hong."""
    if not isinstance(raw, str):
        return None
    raw = re.sub(r"<think>[\s\S]*?</think>", "", raw)
    m = re.search(r"\{[\s\S]*?\}", raw)
    if not m:
        return None
    try:
        q = json.loads(m.group()).get("question")
    except Exception:
        return None
    return q.strip() if isinstance(q, str) and q.strip() else None


def _nums(s):
    return re.findall(r"\b\d+(?:[.,]\d+)?\b", s)


def llm_guard(original, rewritten):
    if not isinstance(rewritten, str) or not (6 <= len(rewritten) <= 400):
        return False, "bad-rewrite"
    old, new = norm(original), norm(rewritten)
    on, nn = _nums(old), _nums(new)
    # moi so cua cau goc phai con (cho phep 26 -> 2026)
    for n in on:
        if n not in nn and not (len(n) == 2 and ("20" + n) in nn):
            return False, "dropped-number"
    # khong duoc them so moi (tru 20xx mo rong tu xx)
    for n in nn:
        if n not in on and not (len(n) == 4 and n.startswith("20") and n[2:] in on):
            return False, "added-number"
    if any(w in old for w in _REL) != any(w in new for w in _REL):
        return False, "changed-relative-time"
    for a, b in (("hom qua", "hom qua"), ("hqua", "hom qua"), ("bua qua", "hom qua")):
        if re.search(r"\b" + a + r"\b", old) and b not in new:
            return False, "lost-yesterday"
    if re.findall(r"\bsize\s*([sml])\b", old) != re.findall(r"\bsize\s*([sml])\b", new):
        return False, "changed-size"
    lo, ln = original.lower(), rewritten.lower()
    if any(w in lo or w in old for w in _PCT) != any(w in ln or w in new for w in _PCT):
        return False, "changed-percent"
    return True, "ok"


# ---- 15/11/2026 (v22): KIEM CHEO cau GOC voi kind cua cau viet lai ----
# Ly do: v21 phai loc TAY 11/19 cau (doanh thu 1 mon ra doanh thu ca thang, "may lon" -> so don, ca sang/chieu,
# khach nhom ...). Bai nop chay lai trong Docker khong co nguoi loc -> phai loc bang luat, tai lap duoc.
# Nguyen tac: model chi duoc SUA CHU; moi dieu kien (mon, khach, nhom, ca, don vi) cua cau GOC ma kind moi
# khong tinh toi -> bo. Tat (ve kieu cu): DATAMATE_LLM_XGUARD=0
_WHOLE = {"revenue", "orders-count", "average-order", "best-revenue-day", "cancel-count", "cancel-rate", "growth-pct"}
_UNIT_Q = re.compile(r"\b(?:bao nhieu|bnhiu|bn|may|nhieu)\s+(?:chiec|cai|hop|chai|goi|lon|ly|dia|to|phan|cuon|bich|tui|thung"
                     r"|vi|vien|kg|ky|bao|bo|doi|cay|thanh|met|m3|tan)\b")
_STOP = {"thang", "nam", "ngay", "tuan", "quy", "cua", "hang", "ban", "duoc", "bao", "nhieu", "tien", "la", "va", "cho",
         "mon", "trong", "nay", "truoc", "doanh", "thu", "so", "tong", "cong", "nhap", "khach", "don", "hom", "qua"}
_items_cache = {}


def _item_bigrams(db):
    k = db.execute("PRAGMA database_list").fetchone()[2]
    if k not in _items_cache:
        names = [r[0] for r in db.execute("SELECT DISTINCT product FROM order_lines WHERE product IS NOT NULL")]
        names += [r[0] for r in db.execute("SELECT name FROM products WHERE name IS NOT NULL")]
        bg = set()
        for n in names:
            t = [w for w in norm(str(n)).split() if w]
            for a, b in zip(t, t[1:]):
                if a not in _STOP and b not in _STOP and not (a.isdigit() and b.isdigit()):
                    bg.add(a + " " + b)
        _items_cache.clear()
        _items_cache[k] = bg
    return _items_cache[k]


def _mid_caps(original):
    """Tu viet hoa giua cau (ten mon/ten rieng): 'ban Dau phu ran', 'chiec iPhone'. Bo qua T11/Th4/NV002/so."""
    toks = re.findall(r"[^\s,.;:?!()]+", original)
    out = []
    for i, w in enumerate(toks[1:], 1):
        if re.match(r"^(T|Th|Q|NV|SL|DT|ĐT)\d", w) or w.isupper() and len(w) <= 4:
            continue
        if (w[:1].isupper() or re.search(r"[a-z][A-Z]", w)) and not re.search(r"[.?!]$", toks[i - 1]):
            out.append(w)
    return out


def cross_guard(original, kind, db):
    """None = nhan; str = ly do bo cau viet lai."""
    if os.environ.get("DATAMATE_LLM_XGUARD", "1") == "0":
        return None
    from common import _DENY_RE, _EXTRA_GUARD, intent_guard
    from strict_guard import question_reason
    s = norm(original)
    if _DENY_RE.search(s):
        return "orig-deny-domain"
    w = question_reason(original, kind)
    # multi-answer / multi-period chi co nghia voi kind 1 so (bang no "tung nguoi", chuoi 3 thang k14 la dung y)
    if w and w not in ("pct-cue-non-pct-kind",) and not (kind not in _WHOLE and w in ("multi-answer", "multi-period")):
        return "orig-strict:" + w
    w = intent_guard(original, kind)
    if w and w.startswith("deny"):
        return "orig-intent:" + w
    if kind in _WHOLE:
        if _EXTRA_GUARD.search(s):
            return "orig-qualifier"
        if _UNIT_Q.search(s):
            return "orig-unit-count"
        if _mid_caps(original):
            return "orig-proper-name"
        try:
            if any(b in s for b in _item_bigrams(db)):
                return "orig-item-name"
        except Exception:
            return "item-check-error"
    # "dot hang" (xe cho) KHONG phai don ban (train sai 3/3); "ddown"/"ddon" = go telex cua "don"
    if kind == "orders-count" and not re.search(r"\b(?:don|dh|ddown|ddon|dhang|bill|hoa don)\b", s):
        return "orders-without-don"
    return None


class CachedRewriter:
    """Doc cau viet lai da chay san (Kaggle, cung model/prompt/greedy) tu jsonl {id, p1, p2}.
    Dung de chay pipeline AI+luat tren Windows ma KHONG chay model (anh dan). DATAMATE_LLM_CACHE=<jsonl>"""

    def __init__(self, path, prompt):
        self.map = {}
        self.prompt = prompt
        for line in open(path, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                self.map[r["id"]] = r.get(prompt)
        self.ok = bool(self.map)
        print(f"[llm] cache {path} prompt={prompt} cau={len(self.map)}", flush=True)

    def rewrite_id(self, qid):
        self.last_raw = self.map.get(qid)
        self.last_reasoning = None
        return parse_output(self.map.get(qid))

    def close(self):
        pass


class LlamaRewriter:
    """Bat llama-server 1 lan, goi tung cau (greedy, seed 0 -> lap lai duoc)."""

    def __init__(self, port=8099):
        self.port = port
        self.proc = None
        self.ok = False
        # 15/11/2026: mac dinh p1 (train p1 21 dung/3 sai, p2 12/7 - logs/s131_eval.txt)
        self.prompt = PROMPTS.get(os.environ.get("DATAMATE_LLM_PROMPT", "p1"), SYS_P1)
        if os.environ.get("DATAMATE_LLM", "1") == "0":
            print("[llm] tat (DATAMATE_LLM=0)", flush=True)
            return
        if os.name == "nt":  # anh dan: KHONG BAO GIO chay AI tren laptop Windows
            print("[llm] Windows -> khong chay model, chi chay luat", flush=True)
            return
        model = os.environ.get("DATAMATE_LLM_MODEL", "/app/models/Qwen3-4B-Q4_K_M.gguf")
        tries = [(os.environ.get("DATAMATE_LLM_BIN", "/app/llama/cuda/bin/llama-server"), os.environ.get("DATAMATE_LLM_NGL", "99")),
                 (os.environ.get("DATAMATE_LLM_BIN_CPU", "/app/llama/cpu/bin/llama-server"), "0")]
        for binp, ngl in tries:  # GPU truoc, loi thi CPU
            if os.path.exists(binp) and os.path.exists(model) and self._start(binp, model, ngl):
                return
        print("[llm] khong bat duoc llama-server -> chi chay luat", flush=True)

    def _start(self, binp, model, ngl):
        env = dict(os.environ)
        libs = sorted({os.path.dirname(p) for p in glob.glob(os.path.join(os.path.dirname(os.path.realpath(binp)), "**", "*.so*"), recursive=True)})
        libs += sorted({os.path.dirname(p) for p in glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(binp))), "**", "*.so*"), recursive=True)})
        env["LD_LIBRARY_PATH"] = ":".join(libs + [os.path.dirname(os.path.realpath(binp)), env.get("LD_LIBRARY_PATH", "")])
        log = open(os.environ.get("DATAMATE_LLM_LOG", "/tmp/llama_server.log"), "a")
        self.proc = subprocess.Popen([binp, "-m", model, "-ngl", ngl, "-c", "4096", "-np", "1", "--port", str(self.port),
                                      "--host", "127.0.0.1", "--jinja", "--seed", "0"],
                                     stdout=log, stderr=subprocess.STDOUT, env=env)
        for _ in range(300):
            if self.proc.poll() is not None:
                break
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=2).read()
                self.ok = True
                break
            except Exception:
                time.sleep(1)
        # thu 1 cau that de chac backend chay duoc (GPU hong thi /health van co the OK)
        if self.ok:
            try:
                self.raw("dthu hnay bnhiu")
            except Exception as e:
                print("[llm] thu cau dau loi:", repr(e)[:200], flush=True)
                self.ok = False
        print(f"[llm] llama-server {binp} ngl={ngl} ok={self.ok}", flush=True)
        if not self.ok:
            self.close()
        return self.ok


    def raw(self, question):
        body = {"messages": [{"role": "system", "content": self.prompt},
                             {"role": "user", "content": "Chuẩn hoá câu hỏi sau (không trả lời): " + question}],
                "temperature": 0, "top_k": 1, "top_p": 1, "seed": 0, "max_tokens": 160,
                "chat_template_kwargs": {"enable_thinking": False}}
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        msg = json.loads(urllib.request.urlopen(req, timeout=120).read())["choices"][0]["message"]
        # 15/11/2026: giu nguyen van output cua model cho log BTC (thinking tat -> reasoning_content thuong rong)
        self.last_raw = msg.get("content")
        self.last_reasoning = msg.get("reasoning_content") or None
        return msg["content"]

    def rewrite(self, question):
        self.last_raw = None
        self.last_reasoning = None
        if not self.ok:
            return None
        try:
            return parse_output(self.raw(question))
        except Exception as e:  # model loi 1 cau -> bo qua cau do
            print("[llm] loi:", repr(e)[:200], flush=True)
            return None

    def close(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except Exception:
                self.proc.kill()
        self.ok = False
