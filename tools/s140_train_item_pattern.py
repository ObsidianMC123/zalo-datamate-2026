"""15/11/2026: train - cau 'Thang X ban <mon> duoc bao nhieu tien' / 'Tien ban <mon> thang X' : gold + mon co trong DB khong.
  py -X utf8 tools\\s140_train_item_pattern.py
"""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, norm, db_for  # noqa
TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
gold = {g['id']: g for g in read_jsonl(TR / 'answers.jsonl')}
pred = {r['id']: r for r in (json.loads(l) for l in open(ROOT / 'logs' / 'v16_train.jsonl', encoding='utf-8') if l.strip())}
PATS = [r'^thang (\d{1,2}/\d{4}|nay|truoc) ban (.+?) duoc bao nhieu (tien|chiec|cai|cai)',
        r'^tien ban (.+?) thang (\d{1,2}/\d{4}|nay|truoc)',
        r'^(.+?) thang (\d{1,2}/\d{4}),? tien',
        r'ban duoc bao nhieu (chiec|cai|hop|chai|goi|lon|ly|dia|to|phan) (.+)']
c = collections.Counter()
by = collections.defaultdict(list)
for q in read_jsonl(TR / 'questions.jsonl'):
    s = norm(q['question'])
    for i, p in enumerate(PATS):
        if re.search(p, s):
            by[q['business_id']].append((i, q))
            break
for b, lst in sorted(by.items()):
    db = db_for(TR, b, ROOT / 'cache' / 'train_v14')
    names = [r[0] for r in db.execute('SELECT DISTINCT product FROM order_lines') if r[0]]
    for i, q in lst:
        s = norm(q['question'])
        inname = [n for n in names if norm(n) in s]
        g = gold[q['id']]
        pr = pred.get(q['id'], {})
        key = (i, 'name-in-db' if inname else 'NO-name', g['type'], 'zero' if g.get('answer') in (0, 0.0) else '')
        c[key] += 1
        print(i, key[1], '|', q['question'], '| gold', g['type'], str(g.get('answer'))[:40], '| rule', pr.get('kind'), pr.get('status'), str(pr.get('pred', {}).get('answer') if isinstance(pr.get('pred'), dict) else pr.get('pred'))[:30], '|', inname[:2])
    db.close()
for k, v in sorted(c.items()):
    print(v, k)
