"""15/11/2026: vi sao cau 'doanh thu <mon> thang X' (LLM viet lai) ra doanh thu CA THANG?
In ten mat hang gan giong trong DB cua tung biz.
  py -X utf8 tools\\s138_probe_prodrev.py
"""
import json, pathlib, re, sys
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, norm, predict_one  # noqa
PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
CASES = [
    'Đậu phụ rán giòn', 'Canh chua cá trầu', 'Găng tay tất chân sơ sinh set 3 đôi', 'Nước giặt xả D-nee 3000ml',
    'Hoa quả nghiền HiPPiS Organic 100g', 'Cốc sạc nhanh 20W Type-C', 'iPhone 16 Pro Max',
]
qs = read_jsonl(PUB / 'questions.jsonl')
for name in CASES:
    hit = [q for q in qs if norm(name) in norm(q['question'])]
    for q in hit:
        db = db_for(PUB, q['business_id'], ROOT / 'cache' / 'public_v14')
        toks = norm(name).split()
        rows = db.execute('SELECT product, COUNT(*), SUM(amount) FROM order_lines GROUP BY product').fetchall()
        cat = [r[0] for r in db.execute('SELECT name FROM products')]
        sim = [r for r in rows if r[0] and sum(t in norm(r[0]).split() for t in toks) >= max(1, len(toks) - 1)]
        sim2 = [c for c in cat if c and sum(t in norm(c).split() for t in toks) >= max(1, len(toks) - 1)]
        p, k, i = predict_one(q, db)
        print('==', q['id'], q['business_id'], q['as_of_date'], '|', q['question'])
        print('   rules:', k, p.get('type'), str(p.get('answer'))[:60], '|', str(i)[:150])
        print('   lines:', sim[:6], '| n_products_lines', len(rows))
        print('   catalog:', sim2[:6], '| n_catalog', len(cat))
        db.close()
