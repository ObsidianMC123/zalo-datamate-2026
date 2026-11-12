"""02/11/2026 (v9 tham do): tim cau TRAIN theo mau, in gold + trang thai v8.
py -X utf8 tools\\s34_train_patterns.py > logs\\s34_train_patterns.txt
"""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
split = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
def rj(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
qs = {q['id']: q for q in rj(split / 'questions.jsonl')}
gold = {g['id']: g for g in rj(split / 'answers.jsonl')}
v8 = {r['id']: r for r in rj(ROOT / 'logs' / 'v8_train.jsonl')}
PAT = {
    'mtd': r'(tu dau thang|tu mung 1|thang nay).*(cung ky)|(cung ky).*(thang nay|dau thang)',
    'shift': r'\bca (sang|chieu|toi)\b',
    'avg_week': r'(tuan (truoc|roi|trc)).*(trung binh|binh quan|bq|tb)|(trung binh|binh quan|bq|tb).*(tuan (truoc|roi|trc))',
    'nv': r'nhan vien|\bnv\s?\d',
    'kedon': r'ke don|hoat chat|bac si',
    'thanthiet': r'than thiet|khach nu|khach nam',
    'repeat_pct': r'(%|phan tram).*(don tro len|it nhat \d+ don)|(don tro len|it nhat \d+ don).*(%|phan tram)',
    'monthlist': r'lan luot|tung thang|thang sau .*(cao hon|hon) thang truoc|tang lien tuc|thang nao .*cao nhat',
    'chiu': r'ban chiu|ngay phai tra|giao .*dot|\bdot\b',
}
sel = sys.argv[1:] or list(PAT)
for name in sel:
    rx = re.compile(PAT[name])
    rows = [i for i, q in qs.items() if rx.search(norm(q['question']))]
    st = collections.Counter(v8.get(i, {}).get('status') for i in rows)
    gt = collections.Counter(gold[i]['type'] for i in rows)
    print(f'===== {name}: {len(rows)} cau | v8 {dict(st)} | gold type {dict(gt)}')
    for i in rows[:40]:
        q = qs[i]; r = v8.get(i, {})
        print(f"  {q['business_id'][-3:]} {q['as_of_date']} {str(r.get('status'))[:7]:7s} {str(r.get('kind'))[:18]:18s} gold={json.dumps(gold[i]['answer'], ensure_ascii=False)[:70]}({gold[i]['type']}) | {q['question'][:150]}")

