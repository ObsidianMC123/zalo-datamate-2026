"""13/11/2026: prototype 'mat hang e' (rulebook: da tung ban truoc ky, trong ky khong co don hop le nao mua).
  py -X utf8 tools\\s128_dead_proto.py [schema]
"""
import json, pathlib, re, sys, datetime as dt, unicodedata
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for  # noqa

TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')


def fold(x):
    s = str(x).replace('đ', 'd').replace('Đ', 'D')
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', s.lower())


DEAD = re.compile(r'khong ban duoc|khong ai mua|\be\b|ban cham|khong ban ra|hok ban|ban (?:khong|ko|hong|hok) (?:duoc|dc)|khong bans')


def period(f, asof):
    m = re.search(r'(\d{1,2})/(\d{1,2})/(20\d\d)\D+(?:den het|den|toi het|toi)\s+(\d{1,2})/(\d{1,2})/(20\d\d)', f)
    if m:
        a = dt.date(int(m[3]), int(m[2]), int(m[1])); b = dt.date(int(m[6]), int(m[5]), int(m[4]))
        return a, b
    m = re.search(r'\b(\d{1,3}) ngay (?:gan nhat|gan day|qua|vua qua)\b', f)
    if m:
        d = dt.date.fromisoformat(asof); n = int(m[1])
        return d - dt.timedelta(days=n - 1), d
    return None


if len(sys.argv) > 1 and sys.argv[1] == 'schema':
    db = db_for(TR, 'biz_115', ROOT / 'cache' / 'train_v14')
    for (n, s) in db.execute("select name, sql from sqlite_master where type='table'"):
        print(s)
    print(db.execute('select * from order_lines limit 3').fetchall())
    print(db.execute('select * from orders limit 3').fetchall())
    print(db.execute('select status,count(*) from orders group by 1').fetchall())
    sys.exit()

KEY = sys.argv[2] if len(sys.argv) > 2 else 'product'
for split, cache, is_train in ((TR, 'train_v14', True), (PUB, 'public_v14', False)):
    gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')} if is_train else {}
    for q in read_jsonl(split / 'questions.jsonl'):
        f = fold(q['question'])
        if not DEAD.search(f) or not re.search(r'mat hang|mon|mawtj|san pham|\bsp\b|hangf', f):
            continue
        p = period(f, q['as_of_date'])
        if not p:
            print('NOPERIOD', q['id'], q['question']); continue
        a, b = p
        db = db_for(split, q['business_id'], ROOT / 'cache' / cache)
        before = {r[0] for r in db.execute(f"select distinct l.{KEY} from order_lines l join orders o on o.id=l.order_id where o.status='valid' and o.order_date < ?", (a.isoformat(),))}
        inn = {r[0] for r in db.execute(f"select distinct l.{KEY} from order_lines l join orders o on o.id=l.order_id where o.status='valid' and o.order_date >= ? and o.order_date < ?", (a.isoformat(), (b + dt.timedelta(days=1)).isoformat()))}
        dead = sorted(x for x in before - inn if x)
        g = gold.get(q['id'], {}).get('answer', '?')
        ok = 'OK ' if g == len(dead) else ('BAD' if is_train else 'PUB')
        print(ok, q['id'], q['business_id'], a, b, 'pred', len(dead), 'gold', g, dead[:6], '|', q['question'][:70])
        db.close()
