"""12/11/2026: cau public v13c abstain co 'gia' + 'ngay' -> ly do build_price_change truot.
  py -X utf8 tools\\s102_debug_pc.py
"""
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, db_for, canon, norm, build_price_change  # noqa

PU = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v13c.jsonl')}
dbs = {}
for q in read_jsonl(PU / 'questions.jsonl'):
    if sub[q['id']]['type'] != 'abstain':
        continue
    n = norm(q['question'])
    if not (re.search(r'\bgia\b|\blen \d', n) and 'ngay' in n):
        continue
    b = q['business_id']
    if b not in dbs:
        dbs[b] = db_for(PU, b, ROOT / 'cache' / 'public_v12')
    for lab, s in (('raw', q['question']), ('canon', canon(q['question']))):
        try:
            r = build_price_change(s, q['as_of_date'], dbs[b], norm)
        except Exception as ex:
            r = 'ERR ' + repr(ex)
        print(f"{q['id']} {b[-3:]} {lab}: {r}")
    print('    ', q['question'])
