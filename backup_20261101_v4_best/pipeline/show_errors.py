"""In các câu sai trên train để sửa luật:  py pipeline\\show_errors.py biz_117 [kind] [số_dòng]"""
import json, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parents[1]
biz = sys.argv[1] if len(sys.argv) > 1 else ""
kind = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "-" else ""
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 15
n = 0
for s in (ROOT / "logs" / "train_eval_details.jsonl").open(encoding="utf-8"):
    r = json.loads(s)
    if r["status"] != "wrong" or (biz and r["business_id"] != biz) or (kind and r["kind"] != kind):
        continue
    p, g = r["pred"], r["gold"]
    print(f"[{r['business_id']}] {r['kind']} | {r['question']}\n   PRED {p.get('type')} {str(p.get('answer'))[:100]}\n   GOLD {g.get('type')} {str(g.get('answer'))[:100]}")
    n += 1
    if n >= lim:
        break
