"""02/11 plan v6: phan tich train v5 - loai dap an (gold type) cua cau dang abstain, dac biet 'unanswerable'.
  py -X utf8 tools\\s4_gold_types.py > logs\\s4_gold_types.txt
"""
import collections as C, json, pathlib, random
ROOT = pathlib.Path(r'D:\workspacezalo')
rows = [json.loads(l) for l in open(ROOT / 'logs' / 'v5_train.jsonl', encoding='utf-8') if l.strip()]
print('N', len(rows))
print('gold type all:', C.Counter(r['gold']['type'] for r in rows).most_common())
ab = [r for r in rows if r['status'] == 'abstain']
print('abstain', len(ab), 'gold type:', C.Counter(r['gold']['type'] for r in ab).most_common())
wr = [r for r in rows if r['status'] == 'wrong']
print('wrong', len(wr), 'gold type:', C.Counter(r['gold']['type'] for r in wr).most_common())
un = [r for r in rows if r['gold']['type'] == 'unanswerable']
print('\n=== unanswerable: kind cua v5 ===')
print(C.Counter(r['kind'] for r in un).most_common(30))
print('\n=== unanswerable: reason ===')
print(C.Counter((r['gold'].get('reason') or '')[:70] for r in un).most_common(40))
random.seed(1)
print('\n=== 60 vi du unanswerable ===')
for r in random.sample(un, min(60, len(un))):
    print(r['business_id'], '|', r['question'], '|', (r['gold'].get('reason') or '')[:90])
print('\n=== abstain theo kind x gold type (top 40) ===')
for (k, t), v in C.Counter((r['kind'], r['gold']['type']) for r in ab).most_common(40):
    print(f'{v:5} {k:35} {t}')
