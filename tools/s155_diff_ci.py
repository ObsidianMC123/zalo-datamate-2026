"""15/11/2026: so submission CI voi public_v22 va in log tung cau (questions.jsonl trong artifact shard) cua cau khac.
  py -X utf8 tools\\s155_diff_ci.py <thu_muc_artifact_da_tai>"""
import glob, json, os, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
d = pathlib.Path(sys.argv[1])
rd = lambda p: [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
a = {r["id"]: r for r in rd(ROOT / "submissions" / "public_v22.jsonl")}
b = {r["id"]: r for r in rd(d / "submission" / "submission.jsonl")}
diff = [i for i in a if a[i] != b.get(i)]
logs = {}
for p in glob.glob(str(d / "shard-*" / "logs" / "questions.jsonl")):
    for r in rd(p):
        logs[r["id"]] = r
print("so cau log:", len(logs))
for i in diff:
    print("ID", i, "\n v22:", a[i], "\n ci :", b.get(i))
    print(" log:", json.dumps(logs.get(i), ensure_ascii=False)[:3000])
loc = {r["id"]: r for r in rd(ROOT / "logs" / "v23log" / "questions.jsonl")}
for i in diff:
    print(" local log:", json.dumps(loc.get(i), ensure_ascii=False)[:2000])
