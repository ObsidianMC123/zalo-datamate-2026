"""12/11/2026: trace tung tang predict cho cau doi gia ma build_price_change co so nhung predict_one abstain."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
import common  # noqa
from common import db_for, read_jsonl  # noqa
for split, cache, key in [(r'C:\Users\PC\Downloads\public_test\public_test', 'public_v12', 'Sua dac Ong Tho'),
                          (r'C:\Users\PC\Downloads\public_test\public_test', 'public_v12', 'dau goi clear'),
                          (r'C:\Users\PC\Downloads\train\train', 'train_v12', 'đổi gias')]:
    sp = pathlib.Path(split)
    for q in read_jsonl(sp / 'questions.jsonl'):
        if key in q['question']:
            db = db_for(sp, q['business_id'], ROOT / 'cache' / cache)
            print(q['question'][:80])
            for f in ('_predict_raw', '_predict_strict', '_predict_v6', '_predict_v7', '_predict_v10', 'predict_one'):
                try:
                    print(f'  {f:16s}', getattr(common, f)(q, db))
                except Exception as ex:
                    print(f'  {f:16s} ERR', ex)
