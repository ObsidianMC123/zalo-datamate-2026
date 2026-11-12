"""v7b (01/11/2026): public_v7 + mo gate 4 kind (train cache moi 0 sai), NHUNG customer-repeat-rate chi giu
cau co dau hieu hoi PHAN TRAM ro rang (phan tram/ti le/chiem/%) - cau "trong so khach ... may khach mua tu N don"
co the la hoi SO KHACH chu khong phai % -> bo.
  py pipeline\\predict.py ... --gate config\\gate_v7b.json --out submissions\\public_v7b_raw.jsonl
  py -X utf8 tools\\make_v7b.py"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
v7 = [json.loads(l) for l in open(ROOT / 'submissions' / 'public_v7.jsonl', encoding='utf-8') if l.strip()]
raw = {r['id']: r for r in map(json.loads, open(ROOT / 'submissions' / 'public_v7b_raw.jsonl', encoding='utf-8'))}
PCT = re.compile(r'\b(?:phan tram|ti le|ty le|chiem)\b')
out, kept, dropped = [], 0, 0
for r in v7:
    i = r['id']
    if r['type'] == 'abstain' and raw[i]['type'] != 'abstain':
        k = ck[i]['kind']
        q = ck[i]['question']
        if k == 'customer-repeat-rate' and not (PCT.search(norm(q)) or '%' in q):
            dropped += 1
            out.append(r); continue
        kept += 1
        out.append(raw[i]); continue
    out.append(r)
with open(ROOT / 'submissions' / 'public_v7b.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
print('v7b: them', kept, 'cau | bo', dropped, 'cau customer-repeat-rate khong ro hoi % | answered',
      sum(r['type'] != 'abstain' for r in out), '/', len(out))
