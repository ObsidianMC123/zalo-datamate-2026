"""v10 (02/11/2026): mo gate cho kind v-* theo train, ghep public_v10 = public_v9 + cau v10 (chi cau v9 abstain)."""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, write_jsonl, score  # noqa
G = {g['id']: g for g in read_jsonl(r'C:\Users\PC\Downloads\train\train\answers.jsonl')}
TP = json.loads((ROOT / 'logs' / 's51_v10_train_preds.json').read_text(encoding='utf-8'))
PP = json.loads((ROOT / 'logs' / 's51_v10_public_preds.json').read_text(encoding='utf-8'))
st = collections.defaultdict(collections.Counter)
for qid, (p, k) in TP.items():
    st[k][score(p, G[qid])] += 1
gp = ROOT / 'config' / 'gate.json'
gate = json.loads(gp.read_text(encoding='utf-8'))
for k, c in sorted(st.items()):
    ok = c['wrong'] == 0 and c['correct'] >= 3
    gate['kinds'][k] = {'correct': c['correct'], 'wrong': c['wrong'],
                        'precision': round(c['correct'] / max(1, c['correct'] + c['wrong']), 4), 'allowed': ok,
                        'note': 'v10 02/11/2026 train (tools/s51_eval_v10.py, chi cau v9 abstain)'}
    print(f'{k:20s} {dict(c)} allowed={ok}')
gp.write_text(json.dumps(gate, ensure_ascii=False, indent=1), encoding='utf-8')
sub = read_jsonl(ROOT / 'submissions' / 'public_v9.jsonl')
out, add = [], collections.Counter()
for r in sub:
    if r['type'] == 'abstain' and r['id'] in PP:
        p, k = PP[r['id']]
        if gate['kinds'].get(k, {}).get('allowed'):
            out.append(p); add[k] += 1; continue
    out.append(r)
assert len(out) == 1000 and len({r['id'] for r in out}) == 1000
write_jsonl(ROOT / 'submissions' / 'public_v10.jsonl', out)
print('public_v10 answered', sum(r['type'] != 'abstain' for r in out), 'added', dict(add))
