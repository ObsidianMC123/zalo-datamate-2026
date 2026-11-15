"""13/11/2026: tham do cau 'so don co mua hang nhom X' + 'so don tien hang tu N tro len' + 'giao tu 2 dot' tren train (co gold)
  py -X utf8 tools\\s107_probe_grpord.py > logs\\s107_probe_grpord.txt
"""
import json, pathlib, re, sqlite3, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, canon  # noqa

TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
qs = read_jsonl(TR / 'questions.jsonl')
gold = {g['id']: g for g in read_jsonl(TR / 'answers.jsonl')}
v12 = {r['id']: r for r in read_jsonl(ROOT / 'logs' / 'v12_train.jsonl')}
PATS = {
    'grp': re.compile(r'\bdon\b.*\bnhom\b|\bnhom\b.*\bdon\b'),
    'minrev': re.compile(r'\bdon\b.*(?:tien hang|gia tri).*(?:tro len|it nhat|tren)'),
    'dot': re.compile(r'\bdot\b|\bchuyen\b'),
}
for name, p in PATS.items():
    print('=====', name)
    for q in qs:
        c = canon(q['question'])
        if p.search(c) and re.search(r'\bdon\b', c):
            r = v12.get(q['id'], {})
            g = gold[q['id']]
            print(f"{q['id']} {q['business_id']} {r.get('status')} {r.get('kind')} gold={json.dumps({k: v for k, v in g.items() if k != 'id'}, ensure_ascii=False)[:120]}\n   {q['question']}")
db = sqlite3.connect(ROOT / 'cache' / 'train_v12' / 'biz_101.sqlite')
for (n, s) in db.execute("select name, sql from sqlite_master where type='table'"):
    print(s)
