"""12/11/2026: vi sao cau doi gia public (time-period-not-understood) khong vao price_change? In ly do + norm.
  py -X utf8 tools\\s95_pc_probe.py
"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import db_for, read_jsonl  # noqa
from datamate_rule_planner import norm  # noqa
from price_change import build_price_change, TRIGGER  # noqa

SPLIT = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint_v12.json').read_text(encoding='utf-8'))
qs = {q['id']: q for q in read_jsonl(SPLIT / 'questions.jsonl')}
PAT = re.compile(r'(len gia|tang gia|doi gia|giam gia|lên giá|tăng giá|đổi giá|lên \d)', re.I)
dbs = {}
for i, c in ck.items():
    if c['pred'].get('type') != 'abstain':
        continue
    q = qs[i]; s = norm(q['question'])
    if not (TRIGGER.search(s) or PAT.search(q['question']) or re.search(r'\blen \d', s)):
        continue
    b = q['business_id']
    if b not in dbs:
        dbs[b] = db_for(SPLIT, b, ROOT / 'cache' / 'public_v12')
    v, det = build_price_change(q['question'], q['as_of_date'], dbs[b], norm)
    print(i, b, c['kind'], '->', v, det)
    print('   Q:', q['question'])
    print('   N:', s)
