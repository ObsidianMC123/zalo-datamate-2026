"""In cac cau public theo kind/info: py -X utf8 tools\\dump_kind.py <kind> [max]"""
import json, sys, pathlib
ck = json.loads(pathlib.Path(r'D:\workspacezalo\logs\public_test_checkpoint.json').read_text(encoding='utf-8'))
k = sys.argv[1]; m = int(sys.argv[2]) if len(sys.argv) > 2 else 999
i = 0
for qid, c in ck.items():
    if c['kind'] == k or str(c.get('info', '')).startswith(k):
        print(qid, c['business_id'], c['pred'].get('type'), '|', c['question'], '|', str(c.get('info'))[:60])
        i += 1
        if i >= m:
            break
