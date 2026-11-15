"""15/11/2026: do tren train cac dau hieu 'unanswerable':
 (A) thang duoc hoi nam NGOAI khoang du lieu don hang cua biz (khong co don nao thang do)
 (B) hoi theo gioi tinh khach (khach nu/khach nam)
 (C) hoi theo dia chi khach (duong X)
In gold type theo tung nhom + luat hien tai dang tra gi.  --public: liet ke cau public tuong ung + v21 dang tra gi.
  py -X utf8 tools\\s143_unans_probe.py [--public]
"""
import collections, datetime as dt, json, pathlib, re, sys
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, norm, db_for  # noqa
PUBLIC = '--public' in sys.argv
SP = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test') if PUBLIC else pathlib.Path(r'C:\Users\PC\Downloads\train\train')
CACHE = ROOT / 'cache' / ('public_v14' if PUBLIC else 'train_v14')
if PUBLIC:
    sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v21.jsonl')}
    gold = {}
else:
    gold = {g['id']: g for g in read_jsonl(SP / 'answers.jsonl')}
    sub = {r['id']: r.get('pred') if isinstance(r.get('pred'), dict) else {'type': r.get('status')}
           for r in (json.loads(l) for l in open(ROOT / 'logs' / 'v16_train.jsonl', encoding='utf-8') if l.strip())}
    st = {r['id']: r.get('status') for r in (json.loads(l) for l in open(ROOT / 'logs' / 'v16_train.jsonl', encoding='utf-8') if l.strip())}

MON = re.compile(r'\b(?:thang|th|t)\s?(\d{1,2})\s*(?:/|-|nam\s)\s*(\d{4}|\d{2})\b|\b(\d{1,2})[/-](20\d{2})\b')


MON2 = re.compile(r'(?<![\d/-])(\d{1,2})\s?[/-]\s?(20\d{2}|\d{2})(?![\d/-])')


def months(s):
    out = []
    if '--wide' in sys.argv:
        s2 = re.sub(r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b', ' ', s)  # bo ngay day du dd/mm/yyyy
        for m in MON2.finditer(s2):
            mm, yy = int(m.group(1)), int(m.group(2))
            yy = yy + 2000 if yy < 100 else yy
            if 1 <= mm <= 12 and 2020 <= yy <= 2030 and (yy, mm) not in out:
                out.append((yy, mm))
    for m in MON.finditer(s):
        mm, yy = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        mm, yy = int(mm), int(yy)
        if yy < 100:
            yy += 2000
        if 1 <= mm <= 12 and 2020 <= yy <= 2030:
            out.append((yy, mm))
    return out


c = collections.Counter()
by = collections.defaultdict(list)
for q in read_jsonl(SP / 'questions.jsonl'):
    by[q['business_id']].append(q)
for b, qs in sorted(by.items()):
    db = db_for(SP, b, CACHE)
    have = {tuple(map(int, r[0].split('-'))) for r in db.execute("SELECT DISTINCT substr(order_date,1,7) FROM orders WHERE order_date IS NOT NULL") if r[0]}
    for q in qs:
        s = norm(q['question'])
        ms = months(s)
        tags = []
        if have and ms and any(m not in have for m in ms):
            tags.append('A-month-no-data')
        if have and ms and re.search(r'\b(thang lien truoc|thang truoc do|lien trc|thang lien trc|thang trc)\b', s):
            y, m = ms[0]
            pm = (y - 1, 12) if m == 1 else (y, m - 1)
            if pm not in have:
                tags.append('D-prev-month-no-data')
        if re.search(r'\bkhach (nu|nam)\b', s):
            tags.append('B-gender')
        if re.search(r'\b(o )?duong [a-z]', s) and 'khach' in s:
            tags.append('C-street')
        for t in tags:
            if PUBLIC:
                cur = sub[q['id']]
                c[(t, cur['type'] if cur['type'] in ('abstain', 'unanswerable') else 'answered')] += 1
                print(t, b, cur['type'], str(cur.get('answer'))[:25], '|', q['question'], '| months', ms, 'min', min(have) if have else None, 'max', max(have) if have else None)
            else:
                g = gold[q['id']]['type']
                c[(t, 'gold=' + ('unans' if g == 'unanswerable' else 'answer'), 'rule=' + str(st.get(q['id'])))] += 1
                if g != 'unanswerable' or t != 'A-month-no-data':
                    print(t, b, 'gold', g, str(gold[q['id']].get('answer'))[:25], '| rule', st.get(q['id']), '|', q['question'], '|', ms)
    db.close()
for k, v in sorted(c.items()):
    print(v, k)
