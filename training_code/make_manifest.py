"""Write /code/training_code/data_manifest.json (run at docker build time, see docker/Dockerfile.llm).

Lists every file under the given roots with local path, size in bytes and SHA-256, plus dataset counts
and the public source of the base model. Usage:
    python3 make_manifest.py <out.json> <root1> [<root2> ...]
"""
import hashlib, json, os, pathlib, sys, time


def sha256(p, buf=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(buf)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def count_lines(p):
    with open(p, encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


out = pathlib.Path(sys.argv[1])
roots = [pathlib.Path(r) for r in sys.argv[2:]]
files = []
for root in roots:
    if not root.exists():
        continue
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for fn in sorted(filenames):
            p = pathlib.Path(dirpath) / fn
            if p.resolve() == out.resolve() or p.is_symlink():
                continue
            files.append({"path": str(p), "size_bytes": p.stat().st_size, "sha256": sha256(p)})

datasets = {}
tr = pathlib.Path("/code/training_code/data/train")
if (tr / "questions.jsonl").exists():
    biz = sorted(d.name for d in (tr / "data").iterdir() if d.is_dir()) if (tr / "data").exists() else []
    datasets["train"] = {
        "source": "Zalo AI Challenge 2026 DataMate - organizer-provided training split (train.zip, files dated 2026-10-25)",
        "path": str(tr),
        "questions": count_lines(tr / "questions.jsonl"),
        "answers": count_lines(tr / "answers.jsonl") if (tr / "answers.jsonl").exists() else 0,
        "businesses": len(biz),
        "split_usage": "development set for the rule engine and for the answer gate (no model training); "
                       "no separate validation split - leave-one-business-out on train is used instead (src/tune_gate.py)",
    }

manifest = {
    "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "training_performed": False,
    "note": "No model weights were trained or fine-tuned. The only learned artefact is config/gate.json "
            "(which rule kinds may answer), chosen from precision on the train split.",
    "base_models": [{
        "name": "Qwen3-4B (GGUF Q4_K_M)",
        "public_url": "https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/bc640142c66e1fdd12af0bd68f40445458f3869b/Qwen3-4B-Q4_K_M.gguf",
        "repo": "Qwen/Qwen3-4B-GGUF",
        "revision": "bc640142c66e1fdd12af0bd68f40445458f3869b",
        "file": "Qwen3-4B-Q4_K_M.gguf",
        "size_bytes": 2497280256,
        "sha256": "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5",
        "license": "apache-2.0",
        "parameters": "4.0B",
        "original_release": "2025-04-29 (Qwen3 series)",
        "local_path_in_image": "/code/models/Qwen3-4B-Q4_K_M.gguf",
        "used_for": "inference only (question rewriting); packaged inside the image",
    }],
    "datasets": datasets,
    "files": files,
    "file_count": len(files),
    "total_bytes": sum(f["size_bytes"] for f in files),
}
out.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
print("manifest:", out, "files", len(files), "bytes", manifest["total_bytes"], "datasets", datasets and {k: v["questions"] for k, v in datasets.items()})
