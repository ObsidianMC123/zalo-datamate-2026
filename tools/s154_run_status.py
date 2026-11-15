"""15/11/2026: xem trang thai tung job/step cua 1 run docker-llm.  py -X utf8 tools\\s154_run_status.py <run_id>"""
import json, subprocess, sys

rid = sys.argv[1]
d = json.loads(subprocess.check_output(["gh", "run", "view", rid, "-R", "ObsidianMC123/zalo-datamate-2026", "--json", "status,conclusion,jobs"], text=True, encoding="utf-8"))
print("RUN", rid, d["status"], d["conclusion"])
for j in d["jobs"]:
    print(f"- {j['name']}: {j['status']} {j['conclusion']}")
    if j["name"] == "export" or j["conclusion"] not in ("success", ""):
        for s in j.get("steps", []):
            print(f"    {s['name'][:70]} | {s['status']} {s['conclusion']}")
