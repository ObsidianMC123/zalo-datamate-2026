"""v9: vi sao cau thuoc (ke don/hoat chat) train chua tra loi. py -X utf8 tools\\s44_dbg_drug.py [n]"""
import json, pathlib, re, sys, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, canon, fix_typos  # noqa
import extra3
from extra import _period
from extra2 import _src
from sidecols import drugs
from datamate_rule_planner import norm
split = pathlib.Path(r'C:\Users\PC\Downloads\train\train'); cache = ROOT / 'cache' / 'train_v4'
gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')}
n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
seen = 0
for q in read_jsonl(split / 'questions.jsonl'):
    if not re.search(r'ke don|hoat chat|bac si', norm(q['question'])):
        continue
    db = db_for(split, q['business_id'], cache)
    import datetime as dt
    s = fix_typos(canon(re.sub(r"\b(tháng|thang|tuần|tuan|th) (?:rồi|roi|rùi|rui)\b", r"\1 trước", q['question'], flags=re.I)))
    r = extra3.f_drug(s, dt.date.fromisoformat(q['as_of_date']), db)
    if r:
        continue
    dd = drugs(db, _src(db))
    info = f"skus={len(dd['sku'])} names={len(dd['name'])}"
    p = _period(s, dt.date.fromisoformat(q['as_of_date']), db)
    lines = None
    if p:
        rows = db.execute("SELECT l.sku, l.product, l.amount FROM order_lines l JOIN orders o ON o.id=l.order_id WHERE " + extra3._w(*p)).fetchall()
        miss = [x for x in rows if not (dd['sku'].get((x[0] or '').rsplit('|', 1)[-1]) or dd['name'].get(re.sub(r'\s+', ' ', x[1] or '').strip().lower()))]
        lines = f"rows={len(rows)} miss={len(miss)} ex={miss[:2]}"
    print(q['business_id'], q['id'], '|', s, '|', info, '| p=', p, lines, '| gold', gold[q['id']]['answer'])
    seen += 1
    if seen >= n:
        break
