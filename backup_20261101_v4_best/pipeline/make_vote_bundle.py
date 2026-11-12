"""Gói nhẹ cho Colab chạy qwen_sql_vote.py: SQLite đã chuẩn hoá + câu hỏi + checkpoint luật hiện tại.
  py pipeline\\make_vote_bundle.py  -> colab\\vote_bundle.zip
"""
import pathlib, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
TRAIN = pathlib.Path(r"C:\Users\PC\Downloads\train\train")
PUB = pathlib.Path(r"C:\Users\PC\Downloads\public_test\public_test")
out = ROOT / "colab" / "vote_bundle.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for sub in ("train", "public_test"):
        for p in sorted((ROOT / "cache" / sub).glob("*.sqlite")):
            z.write(p, f"cache/{sub}/{p.name}")
    z.write(ROOT / "pipeline" / "qwen_sql_vote.py", "pipeline/qwen_sql_vote.py")
    z.write(ROOT / "logs" / "train_checkpoint.json", "logs/train_checkpoint.json")
    z.write(ROOT / "logs" / "public_test_checkpoint.json", "logs/public_test_checkpoint.json")
    z.write(PUB / "questions.jsonl", "splits/public_test/questions.jsonl")
    z.write(TRAIN / "questions.jsonl", "splits/train/questions.jsonl")
    z.write(TRAIN / "answers.jsonl", "splits/train/answers.jsonl")
print(out, round(out.stat().st_size / 1e6, 1), "MB")
