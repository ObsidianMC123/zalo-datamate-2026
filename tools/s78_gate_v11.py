"""v11 (02/11/2026): mo gate cho kind g-* theo train (logs/s71_gp11_train_preds.json, chi kind 0 sai >=3 dung).
Tao them config/gate_v11b.json = gate.json + kind r-*, p-* (KHONG co train - chi dung cho ban v11b)."""
import collections, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, score  # noqa
G = {g['id']: g for g in read_jsonl(r'C:\Users\PC\Downloads\train\train\answers.jsonl')}
TP = json.loads((ROOT / 'logs' / 's71_gp11_train_preds.json').read_text(encoding='utf-8'))
st = collections.defaultdict(collections.Counter)
for qid, (p, k) in TP.items():
    st[k][score(p, G[qid])] += 1
gp = ROOT / 'config' / 'gate.json'
gate = json.loads(gp.read_text(encoding='utf-8'))
for k, c in sorted(st.items()):
    ok = c['wrong'] == 0 and c['correct'] >= 3
    gate['kinds'][k] = {'correct': c['correct'], 'wrong': c['wrong'], 'precision': round(c['correct'] / max(1, c['correct'] + c['wrong']), 4),
                        'allowed': ok, 'note': 'v11 02/11/2026 train (tools/s71_eval_v11.py --mod gp11, moi cau)'}
    print(f'{k:20s} {dict(c)} allowed={ok}')
gp.write_text(json.dumps(gate, ensure_ascii=False, indent=1), encoding='utf-8')
b = json.loads(json.dumps(gate))
for f in ('s71_repair_public_preds.json', 's71_phone_public_preds.json'):
    for qid, (p, k) in json.loads((ROOT / 'logs' / f).read_text(encoding='utf-8')).items():
        b['kinds'].setdefault(k, {'correct': 0, 'wrong': 0, 'allowed': True,
                                  'note': 'v11b 02/11/2026: KHONG co train, mo theo rulebook public muc 6 (sua xe / dien thoai)'})
(ROOT / 'config' / 'gate_v11b.json').write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding='utf-8')
print('gate_v11b kinds r-/p-:', sorted(k for k in b['kinds'] if k[:2] in ('r-', 'p-')))
