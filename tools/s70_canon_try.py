"""02/11/2026 v11: xem canon/fix + I._period tren cau public dev_012/dev_014."""
import datetime as dt, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, canon, fix_typos  # noqa
import imports as I  # noqa
import inspect
print(inspect.signature(I._period))
print(inspect.getsource(I._period)[:1500])
P = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v10.jsonl')}
dates = [dt.date(2025, 7, 1) + dt.timedelta(days=i) for i in range(460)]
for q in read_jsonl(P / 'questions.jsonl'):
    if q['business_id'] not in sys.argv[1].split(',') or sub[q['id']]['type'] != 'abstain':
        continue
    s = fix_typos(canon(q['question']))
    try:
        p = I._period(s, dt.date.fromisoformat(q['as_of_date']), None, dates)
    except Exception as e:
        p = repr(e)
    print(q['id'], q['as_of_date'], '|', s, '|', p)
