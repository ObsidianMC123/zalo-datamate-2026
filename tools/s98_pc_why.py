"""12/11/2026: ly do price_change tra None cho 2 cau (dev_001 sua dac, biz_112 nuoc ep cam L)."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for, read_jsonl  # noqa
from datamate_rule_planner import norm  # noqa
from price_change import build_price_change, _products, _unit_factors  # noqa
for split, cache, key in [(r'C:\Users\PC\Downloads\public_test\public_test', 'public_v12', 'Sua dac Ong Tho'),
                          (r'C:\Users\PC\Downloads\train\train', 'train_v12', 'gias t')]:
    sp = pathlib.Path(split)
    for q in read_jsonl(sp / 'questions.jsonl'):
        if key in q['question']:
            db = db_for(sp, q['business_id'], ROOT / 'cache' / cache)
            print(q['question'])
            print('  ->', build_price_change(q['question'], q['as_of_date'], db, norm))
            k, prods = _products(db, norm(q['question']), norm)
            print('  prods', k, prods)
            if prods:
                print('  fac', _unit_factors(db, prods))
                ph = ','.join('?' * len(prods))
                for r in db.execute(f'SELECT unit, quantity, base_quantity, unit_price, COUNT(*) FROM order_lines WHERE product IN ({ph}) GROUP BY 1,2,3,4 LIMIT 12', prods):
                    print('   ', r)
