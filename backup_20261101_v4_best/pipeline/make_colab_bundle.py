"""Đóng gói những gì Colab cần vào submissions/../colab/zalo_colab_bundle.zip (không gồm file Excel gốc).

  py pipeline\\make_colab_bundle.py --train C:\\Users\\PC\\Downloads\\train\\train --public C:\\Users\\PC\\Downloads\\public_test\\public_test
Rồi upload file zip lên Google Drive: MyDrive/zalo/zalo_colab_bundle.zip
"""
import argparse, pathlib, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--train", required=True)
ap.add_argument("--public", required=True)
ap.add_argument("--no-train-cache", action="store_true", help="bỏ cache train để zip nhẹ hơn (không đo được Qwen trên train)")
a = ap.parse_args()
out = ROOT / "colab" / "zalo_colab_bundle.zip"
files = []
for sub in ("datamate", "pipeline", "config"):
    files += [p for p in (ROOT / sub).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
files += list((ROOT / "cache" / "public_test").glob("*.sqlite"))
files += [p for p in (ROOT / "logs").glob("*_checkpoint.json")]
if not a.no_train_cache:
    files += list((ROOT / "cache" / "train").glob("*.sqlite"))
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in files:
        z.write(p, p.relative_to(ROOT).as_posix())
    z.write(pathlib.Path(a.public) / "questions.jsonl", "splits/public_test/questions.jsonl")
    z.write(pathlib.Path(a.train) / "questions.jsonl", "splits/train/questions.jsonl")
    z.write(pathlib.Path(a.train) / "answers.jsonl", "splits/train/answers.jsonl")
print("BUNDLE", out, round(out.stat().st_size / 1e6, 1), "MB", len(files) + 3, "files")
