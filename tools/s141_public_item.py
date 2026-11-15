"""15/11/2026: public - cau hoi tien ban / so luong cua 1 mon cu the. Mon co trong DB (exact norm) khong? v21 dang tra gi?
  py -X utf8 tools\\s141_public_item.py
"""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, norm, db_for  # noqa
PUB = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v21.jsonl')}
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
PAT = re.compile(r'(?:^|\b)(?:ban|tien ban)\s+(.+?)\s+(?:duoc|dc)\s+(?:bao nhieu|bnhiu|may)|tien ban (.+?) thang|ban duoc bao nhieu (?:chiec|cai|hop|chai|goi|lon|ly|dia|to|phan|cuon|bich|tui|thung) (.+)|^(.+?) thang \d{1,2}/\d{4},? tien')
by = collections.defaultdict(list)
for q in read_jsonl(PUB / 'questions.jsonl'):
    s = norm(q['question'])
    m = PAT.search(s)
    if m:
        by[q['business_id']].append((q, next(g for g in m.groups() if g)))
c = collections.Counter()
for b, lst in sorted(by.items()):
    db = db_for(PUB, b, ROOT / 'cache' / 'public_v14')
    names = [r[0] for r in db.execute('SELECT DISTINCT product FROM order_lines') if r[0]]
    for q, frag in lst:
        s = norm(q['question'])
        inname = [n for n in names if norm(n) in s]
        st = sub[q['id']]['type']
        k = ck.get(q['id'], {}).get('kind')
        key = ('IN-DB' if inname else 'NOT-IN-DB', 'answered' if st != 'abstain' else 'abstain')
        c[key] += 1
        print(b, key, k, '|', q['question'], '| frag:', frag, '|', inname[:2], '|', str(sub[q['id']].get('answer'))[:30])
    db.close()
for k, v in sorted(c.items()):
    print(v, k)
