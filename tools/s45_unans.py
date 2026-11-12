"""v9: cau gold 'unanswerable' tren train -> tim mau chu quan; do do chinh xac mau tren train + liet ke public khop.
py -X utf8 tools\\s45_unans.py"""
import json, pathlib, re, sys, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
from extra3 import UNANS_RX  # noqa
def rj(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
tr = pathlib.Path(r'C:\Users\PC\Downloads\train\train'); pu = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')
gold = {g['id']: g for g in rj(tr / 'answers.jsonl')}
c = collections.Counter(); miss = []
for q in rj(tr / 'questions.jsonl'):
    s = norm(q['question']); g = gold[q['id']]['type']
    hit = bool(UNANS_RX.search(s))
    c[(hit, g == 'unanswerable')] += 1
    if hit and g != 'unanswerable':
        print('FP  ', g, '|', q['question'])
    if not hit and g == 'unanswerable':
        miss.append(q['question'])
print('train (hit, gold_unans):', dict(c))
print('--- train unanswerable chua bat:')
for m in miss:
    print('  MISS |', m)
sub = {r['id']: r for r in rj(ROOT / 'submissions' / 'public_v8.jsonl')}
n = 0
print('--- public khop:')
for q in rj(pu / 'questions.jsonl'):
    if UNANS_RX.search(norm(q['question'])):
        n += 1
        print('  PUB', sub[q['id']]['type'], q['business_id'], '|', q['question'])
print('public hit', n)
