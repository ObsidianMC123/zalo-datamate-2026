"""Ghép đáp án Qwen-vote vào file nộp luật: chỉ điền những câu luật đang abstain và agree >= ngưỡng.
  py pipeline\\merge_vote.py --base submissions\\public_strict_v3.jsonl --vote colab\\vote_public.jsonl \
      --min-agree 0.84 --types number,percent,date,string,list --out submissions\\public_vote_v4.jsonl
Ngưỡng/type chọn theo bảng precision in ra ở vote_train.log (chạy trên train có đáp án).
"""
import argparse, collections, json

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True)
ap.add_argument("--vote", required=True)
ap.add_argument("--min-agree", type=float, default=0.84)
ap.add_argument("--types", default="number,percent,date,string,list")
ap.add_argument("--out", required=True)
a = ap.parse_args()
types = set(a.types.split(","))
read = lambda p: [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]  # noqa
base = read(a.base)
vote = {r["id"]: r for r in read(a.vote)}
out, c = [], collections.Counter()
for p in base:
    v = vote.get(p["id"])
    if p.get("type") == "abstain" and v and v["pred"]["type"] in types and v["agree"] >= a.min_agree - 1e-9:
        out.append(v["pred"])
        c["filled:" + v["pred"]["type"]] += 1
    else:
        out.append(p)
        c["kept:" + p.get("type", "?")] += 1
with open(a.out, "w", encoding="utf-8") as f:
    for p in out:
        f.write(json.dumps(p, ensure_ascii=False) + "\n")
print(a.out, len(out), dict(sorted(c.items())))
print("answered:", sum(1 for p in out if p.get("type") != "abstain"))
