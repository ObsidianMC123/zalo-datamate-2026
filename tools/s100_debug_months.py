"""12/11/2026 (sau public v13c +0.50100): cau public v13c con abstain co dang doanh thu NHIEU THANG ->
in cau canon + ket qua months._months/build_months de biet vi sao truot.
  py -X utf8 tools\\s100_debug_months.py > logs\\s100_debug_months.txt
"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, db_for, canon  # noqa
import months  # noqa

SPLIT = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
CACHE = ROOT / 'cache' / 'public_v12'
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v13c.jsonl')}
qs = [q for q in read_jsonl(SPLIT / 'questions.jsonl') if sub[q['id']]['type'] == 'abstain']
PAT = re.compile(r'doanh thu|dthu|tien ban|ban duoc')
dbs = {}
n = 0
for q in qs:
    cq = canon(q['question'])
    if not PAT.search(cq):
        continue
    ms = months._months(cq)
    if not ms and len(re.findall(r'\bthang \d', cq)) < 2 and 'tung thang' not in cq and 'lien tuc' not in cq \
            and 'luon' not in cq and 'deu cao' not in cq:
        continue
    b = q['business_id']
    if b not in dbs:
        dbs[b] = db_for(SPLIT, b, CACHE)
    try:
        r = months.build_months(cq, q['as_of_date'], dbs[b])
    except Exception as ex:
        r = 'ERR ' + repr(ex)
    n += 1
    print(f"{q['id']} {b[-3:]} asof={q['as_of_date'][:10]}\n   Q : {q['question']}\n   C : {cq}\n   ms={ms} -> {r}")
print('tong', n)
