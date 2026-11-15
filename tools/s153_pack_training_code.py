"""15/11/2026: gom bang chung "training" vao training_code/ (BTC docker_guideline muc 4 + 8).
  py -X utf8 tools\\s153_pack_training_code.py
Chi COPY (khong sua file goc). De train (data/, questions, rulebook, calendar) KHONG dua vao git:
workflow docker-llm (job export) tai tu release data-train va giai nen vao training_code/data/train/ truoc khi build.
"""
import pathlib, shutil

ROOT = pathlib.Path(__file__).resolve().parents[1]
TC = ROOT / "training_code"
TRAIN = pathlib.Path(r"C:\Users\PC\Downloads\train\train")

COPIES = {
    # ma nguon dung de cham train / chon gate / chon prompt AI
    "src": ["pipeline/evaluate_train.py", "pipeline/tune_gate.py", "tools/s131_eval_rewrite.py",
            "tools/s144_eval_xguard.py", "tools/s151_eval_ci_train.py"],
    # sinh cau viet lai bang Qwen3-4B tren Kaggle (chi de DO/chon prompt tren train; luc cham model chay that trong image)
    "data_generation": ["kaggle/kaggle_rewrite.py", "kaggle/DataMate_rewrite_kaggle.ipynb", "kaggle/make_rewrite_ipynb.py",
                        "kaggle/llm_todo.jsonl"],
    # log / bang chung
    "logs": ["logs/train_eval.log", "logs/s131_eval.txt", "logs/s144_p1b.txt", "logs/s144_p1.txt",
             "logs/s151_ci_train_43709738149.txt", "logs/s143_train.txt", "kaggle/rewrite_out.jsonl"],
}

for sub, files in COPIES.items():
    d = TC / sub
    d.mkdir(parents=True, exist_ok=True)
    for f in files:
        src = ROOT / f
        if src.exists():
            shutil.copy2(src, d / src.name)
            print("copy", f, "->", d.relative_to(ROOT))
        else:
            print("THIEU", f)

# lich su gate (moi phien ban deu do tren train truoc khi dung)
gd = TC / "configs" / "gate_history"
gd.mkdir(parents=True, exist_ok=True)
for p in sorted((ROOT / "config").glob("gate_v*.json")):
    shutil.copy2(p, gd / p.name)
shutil.copy2(ROOT / "config" / "gate.json", TC / "configs" / "gate_final.json")
print("gate_history:", len(list(gd.glob("*.json"))), "file")

# dap an train (BTC cung cap) -> nam trong git cua repo private; phan con lai cua de train lay tu release
td = TC / "data" / "train"
td.mkdir(parents=True, exist_ok=True)
shutil.copy2(TRAIN / "answers.jsonl", td / "answers.jsonl")
print("answers.jsonl", (td / "answers.jsonl").stat().st_size, "byte")
