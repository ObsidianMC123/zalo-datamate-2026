"""Bang so cau tra loi public v5 theo kind (va theo biz) + do chinh xac kind do tren train v5.
  py -X utf8 tools\\s3_kind_table.py
"""
import collections as C, json
W = 'D:\\workspacezalo\\'
ck = json.load(open(W + r'logs\public_test_checkpoint.json', encoding='utf-8'))
sub = [json.loads(l) for l in open(W + r'submissions\public_v5.jsonl', encoding='utf-8') if l.strip()]
v4 = {d['id']: d for d in (json.loads(l) for l in open(W + r'submissions\public_v4.jsonl', encoding='utf-8') if l.strip())}
tr = [json.loads(l) for l in open(W + r'logs\v5_train.jsonl', encoding='utf-8') if l.strip()]
tk = C.defaultdict(C.Counter)
for d in tr:
    tk[d['kind']][d['status']] += 1
ans = [p for p in sub if p['type'] != 'abstain']
pk = C.Counter(ck[p['id']]['kind'] for p in ans)
pb = C.Counter(ck[p['id']]['business_id'] for p in ans)
print(f"{'kind':32} {'pub':>4} {'trainD':>6} {'trainS':>6} {'prec':>6}")
for k, n in pk.most_common():
    c = tk[k]; a = c['correct'] + c['wrong']
    print(f"{k:32} {n:4} {c['correct']:6} {c['wrong']:6} {c['correct']/a if a else 0:6.3f}")
print('\npublic answered per biz:', dict(sorted(pb.items())))
same = sum(1 for p in ans if v4[p['id']] == p)
print('v5 answered', len(ans), '| giong v4', same)
