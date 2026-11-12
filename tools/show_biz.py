import json, sys, collections as C
f = sys.argv[1]; biz = sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 40
R = [json.loads(l) for l in open(f, encoding='utf-8') if l.strip()]
sel = [r for r in R if r['business_id'] == biz]
print(biz, C.Counter(r['status'] for r in sel))
print('wrong by kind', C.Counter(r['kind'] for r in sel if r['status'] == 'wrong').most_common())
for r in [r for r in sel if r['status'] == 'wrong'][:n]:
    print('-', r['kind'], '|', r['question'])
    print('   pred', json.dumps(r['pred'].get('answer'), ensure_ascii=False)[:150], ' gold', r['gold']['type'], json.dumps(r['gold'].get('answer'), ensure_ascii=False)[:150])
    print('   sql', (r.get('info') or '')[:300])
