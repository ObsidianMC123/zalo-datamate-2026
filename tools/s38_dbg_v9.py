import json, pathlib, sys, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, canon, fix_typos  # noqa
import extra3
from extra import _span
split = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'); cache = ROOT / 'cache' / 'public_v4b'
ids = sys.argv[1:]
for q in read_jsonl(split / 'questions.jsonl'):
    if q['id'] in ids:
        db = db_for(split, q['business_id'], cache)
        s = fix_typos(canon(q['question']))
        print(q['id'], q['business_id'], q['as_of_date'], _span(db), '|', s)
        print('   COND', extra3.COND.search(s), '->', extra3.build_v9(q['question'], q['as_of_date'], db, canon, fix_typos))
