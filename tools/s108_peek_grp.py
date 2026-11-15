"""13/11/2026: in canon cua cau public 'so don ... nhom' / 'tien hang tu N' + danh sach product_group cua biz.
  py -X utf8 tools\\s108_peek_grp.py
"""
import json, pathlib, re, sqlite3, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, canon  # noqa

PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v13c.jsonl')}
seen = set()
for q in read_jsonl(PUB / 'questions.jsonl'):
    c = canon(q['question'])
    if not re.search(r'\bdon\b|\bdong\b', c):
        continue
    if not (re.search(r'\bnhom\b', c) or 'tien hang' in c):
        continue
    print(q['id'], q['business_id'], q['as_of_date'][:10], sub[q['id']]['type'], '|', q['question'], '\n    C:', c)
    seen.add(q['business_id'])
for b in sorted(seen):
    p = ROOT / 'cache' / 'public_v12' / f'{b}.sqlite'
    db = sqlite3.connect(p)
    gs = db.execute("select product_group, count(*) from products group by 1").fetchall()
    print(b, gs)
