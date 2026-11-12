"""In 1 SQL mau (cau dung) cho moi kind trong v5_train + do chinh xac theo kind."""
import collections as C, json, pathlib
ROOT = pathlib.Path(r'D:\workspacezalo')
rows = [json.loads(l) for l in open(ROOT / 'logs' / 'v5_train.jsonl', encoding='utf-8') if l.strip()]
seen = set()
st = C.defaultdict(C.Counter)
for r in rows:
    st[r['kind']][r['status']] += 1
for r in rows:
    if r['status'] == 'correct' and r['kind'] not in seen:
        seen.add(r['kind'])
        c = st[r['kind']]
        print(f"## {r['kind']}  c/w/a={c['correct']}/{c['wrong']}/{c['abstain']} | {r['question']} | gold={json.dumps(r['gold']['answer'], ensure_ascii=False)[:60]}")
        print('   ', str(r['info'])[:600])
