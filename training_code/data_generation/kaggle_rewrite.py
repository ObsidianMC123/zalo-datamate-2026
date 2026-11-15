# 15/11/2026 - Kaggle (GPU T4, Internet ON). Qwen3-4B Q4_K_M (GGUF chinh hang Qwen, sha256 7485fe6f...) chay bang
# llama.cpp b12398 (ban build san ubuntu cuda-12.8) -> CHI viet lai cau hoi dang abstain thanh cau chuan.
# Luat + SQLite van tinh so tren may (khong co AI). Ket qua: /kaggle/working/rewrite_out.jsonl
# Cung binary + cung gguf + greedy => giong het ban se dong vao Docker.
import base64, gzip, hashlib, json, os, subprocess, sys, time, urllib.request, tarfile, glob

TODO_B64 = "__TODO_B64__"
SYS_P1 = __SYS_P1__
SYS_P2 = __SYS_P2__
TAG = "b12398"
W = "/kaggle/working"
GGUF = f"{W}/Qwen3-4B-Q4_K_M.gguf"
SHA = "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5"
os.chdir(W)


def sh(c):
    print("+", c, flush=True)
    subprocess.run(c, shell=True, check=True)


def fetch(url, dst):
    if not os.path.exists(dst):
        sh(f"wget -q -O {dst} '{url}'")


base = f"https://github.com/ggml-org/llama.cpp/releases/download/{TAG}"
fetch(f"{base}/llama-{TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz", "llama.tgz")
fetch(f"{base}/cudart-llama-{TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz", "cudart.tgz")
os.makedirs("llama", exist_ok=True)
for t in ("llama.tgz", "cudart.tgz"):
    with tarfile.open(t) as z:
        z.extractall("llama")
srv = [p for p in glob.glob("llama/**/llama-server", recursive=True)][0]
libdirs = sorted({os.path.dirname(p) for p in glob.glob("llama/**/*.so*", recursive=True)})
env = dict(os.environ, LD_LIBRARY_PATH=":".join(libdirs + [os.environ.get("LD_LIBRARY_PATH", "")]))
os.chmod(srv, 0o755)
print("server", srv, "libdirs", libdirs, flush=True)
fetch("https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf", GGUF)
h = hashlib.sha256()
with open(GGUF, "rb") as f:
    for b in iter(lambda: f.read(1 << 24), b""):
        h.update(b)
print("sha256", h.hexdigest(), "OK" if h.hexdigest() == SHA else "MISMATCH", flush=True)
assert h.hexdigest() == SHA

todo = [json.loads(l) for l in gzip.decompress(base64.b64decode(TODO_B64)).decode("utf-8").splitlines() if l.strip()]
print("todo", len(todo), flush=True)


def start(ngl, port):
    log = open(f"{W}/server_{port}.log", "w")
    p = subprocess.Popen([srv, "-m", GGUF, "-ngl", str(ngl), "-c", "4096", "-np", "1", "--port", str(port),
                          "--host", "127.0.0.1", "--jinja", "--seed", "0", "-t", str(os.cpu_count())],
                         stdout=log, stderr=subprocess.STDOUT, env=env)
    for _ in range(600):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2).read()
            return p
        except Exception:
            time.sleep(1)
            if p.poll() is not None:
                break
    print(open(f"{W}/server_{port}.log").read()[-4000:])
    raise SystemExit("server khong len")


def ask(port, system, q):
    body = {"messages": [{"role": "system", "content": system},
                         {"role": "user", "content": "Chuẩn hoá câu hỏi sau (không trả lời): " + q}],
            "temperature": 0, "top_k": 1, "top_p": 1, "seed": 0, "max_tokens": 160,
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    r = json.loads(urllib.request.urlopen(req, timeout=300).read())
    return r["choices"][0]["message"]["content"]


def run(port, items, out_path, prompts):
    t0 = time.time()
    with open(out_path, "w", encoding="utf-8") as f:
        for i, o in enumerate(items, 1):
            rec = dict(o)
            for name, system in prompts:
                t = time.time()
                try:
                    rec[name] = ask(port, system, o["question"])
                except Exception as e:
                    rec[name] = None
                    rec[name + "_err"] = repr(e)
                rec[name + "_s"] = round(time.time() - t, 2)
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            if i % 25 == 0 or i == len(items):
                print(f"[{out_path}] {i}/{len(items)} {time.time() - t0:.0f}s | {o['question']} -> {rec[prompts[-1][0]]}", flush=True)


p = start(99, 8080)
run(8080, todo, f"{W}/rewrite_out.jsonl", [("p1", SYS_P1), ("p2", SYS_P2)])
p.terminate()
p.wait()
# kiem tai lap lai CPU (giong may cham neu khong dung GPU): 40 cau dau, prompt p2
p = start(0, 8081)
run(8081, todo[:40], f"{W}/rewrite_cpu40.jsonl", [("p2", SYS_P2)])
p.terminate()
print("ALL DONE", flush=True)
