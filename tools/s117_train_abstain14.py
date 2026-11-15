"""13/11/2026: cau train v14 dang abstain (gold co dap an) -> chia topic x kind; in vi du.
  py -X utf8 tools\\s117_train_abstain14.py [regex_loc_cau] -> logs\\s117_train_abstain14.txt
"""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
src = (ROOT / 'tools' / 's90_abstain_v12.py').read_text(encoding='utf-8').split("\n\nname = sys.argv")[0]
ns = {'__file__': str(ROOT / 'tools' / 's90_abstain_v12.py')}
exec(compile(src, 's90', 'exec'), ns)
topic, A = ns['topic'], ns['A']
rx = re.compile(sys.argv[1]) if len(sys.argv) > 1 else None
rows = [json.loads(l) for l in open(ROOT / 'logs' / 'v14_train.jsonl', encoding='utf-8') if l.strip()]
ct = collections.Counter(); out = []
for r in rows:
    if r['status'] != 'abstain' or r['gold'].get('type') == 'unanswerable':
        continue
    if rx and not rx.search(A(r['question'])):
        continue
    t = topic(r['question']); ct[(t, r['kind'])] += 1
    out.append(f"{t:9s} {r['kind']:24s} {r['business_id']} {r['id']} | {r['question']} || {r['gold']['type']} {json.dumps(r['gold']['answer'], ensure_ascii=False)[:90]} || {str(r.get('info',''))[:60]}")
with open(ROOT / 'logs' / 's117_train_abstain14.txt', 'w', encoding='utf-8') as f:
    f.write(f'train abstain (gold co dap an) {sum(ct.values())}\n')
    for k, c in ct.most_common():
        f.write(f'{c:4d} {k}\n')
    f.write('\n'.join(sorted(out)))
print('total', sum(ct.values()))
for k, c in ct.most_common(45):
    print(c, k)
