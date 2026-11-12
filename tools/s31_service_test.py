"""v8 viec 4: chay f_service tren cac cau public dev_012 (+ moi biz) dang abstain theo v7, in ket qua."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import read_jsonl, db_for, canon, fix_typos  # noqa
import extra2  # noqa
import datetime as dt
split = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'); cache = ROOT / 'cache' / 'public_v4b'
base = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v7.jsonl')}
qs = [q for q in read_jsonl(split / 'questions.jsonl') if base[q['id']]['type'] == 'abstain' and q['business_id'] == 'dev_012']
db = db_for(split, 'dev_012', cache)
from service import load, worker_map  # noqa
d = load(str(split / 'data' / 'dev_012'))
print('tickets', len(d['tickets']) if d else None, 'staff', d and d['staff'])
print('orders', db.execute('select count(*), sum(revenue) from orders').fetchone(), 'sum tien', d and sum(t[2] for t in d['tickets']))
print('worker map', d and worker_map(d))
for q in qs:
    s = extra2.prep(fix_typos(extra2.dialect(canon(q['question']))))
    r = extra2.f_service(s, dt.date.fromisoformat(q['as_of_date']), db)
    print(json.dumps(r, ensure_ascii=False), '|', s)
