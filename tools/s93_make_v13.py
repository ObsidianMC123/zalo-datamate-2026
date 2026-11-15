"""12/11/2026 v13: v12 + mo gate cac kind train v12 0 sai:
  customer-repeat-rate 14/0, most-frequent-customer 10/0, payment-share 5/0, sales-channel-revenue 4/0, base-unit-quantity 2/0
  (logs\\v12_train.jsonl, tools\\s92_kind_v12.py). products-min-orders (1/3), repeat-customer-count (0/1) VAN CHAN.
  v13b = v13 + m6-growth (KHONG co cau train; cung nguon doanh thu thang voi m6-list 18/0, m6-best-month 15/0).
Sinh: config\\gate_v13.json, config\\gate_v13b.json, submissions\\public_v13.jsonl, submissions\\public_v13b.jsonl
(lap tu logs\\public_test_checkpoint_v12.json - predict.py chi ap gate o buoc cuoi, dong 62).
Kiem lai bang: py pipeline\\predict.py ... --cache cache\\public_v12 --gate config\\gate_v13.json
  py -X utf8 tools\\s93_make_v13.py
"""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa

OPEN = {'customer-repeat-rate': (14, 0), 'most-frequent-customer': (10, 0), 'payment-share': (5, 0),
        'sales-channel-revenue': (4, 0), 'base-unit-quantity': (2, 0)}
OPEN_B = {'m6-growth': (0, 0)}
NOTE = 'v13 12/11/2026: train v12 (logs/v12_train.jsonl) 0 sai -> mo'
NOTE_B = 'v13b 12/11/2026: KHONG co train; cung nguon doanh thu thang m6-list/m6-best-month -> mo thu'
PCT = re.compile(r'\b(?:phan tram|ti le|ty le|chiem)\b')

gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))


def make_gate(extra, name):
    g = json.loads(json.dumps(gate))
    for k, (c, w) in extra.items():
        g['kinds'].setdefault(k, {}).update({'correct': c, 'wrong': w, 'allowed': True,
                                             'note': NOTE_B if k in OPEN_B else NOTE})
    (ROOT / 'config' / name).write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding='utf-8')
    return g['kinds']


g13 = make_gate(OPEN, 'gate_v13.json')
g13b = make_gate({**OPEN, **OPEN_B}, 'gate_v13b.json')
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint_v12.json').read_text(encoding='utf-8'))
v12 = [json.loads(l) for l in open(ROOT / 'submissions' / 'public_v12.jsonl', encoding='utf-8') if l.strip()]


def build(g, name):
    out, add = [], collections.Counter()
    for r in v12:
        i = r['id']; c = ck[i]; p = c['pred']
        if r['type'] == 'abstain' and p.get('type') != 'abstain' and g.get(c['kind'], {}).get('allowed'):
            if c['kind'] == 'customer-repeat-rate' and not (PCT.search(norm(c['question'])) or '%' in c['question']):
                out.append(r); add['bo:customer-repeat-rate khong ro %'] += 1; continue
            out.append({k: p[k] for k in ('id', 'type', 'answer')}); add[c['kind']] += 1; continue
        if r['type'] != 'abstain' and p != r and {k: p.get(k) for k in ('id', 'type', 'answer')} != r:
            add['CANH BAO lech v12'] += 1
        out.append(r)
    assert len(out) == 1000 and len({r['id'] for r in out}) == 1000
    with open(ROOT / 'submissions' / name, 'w', encoding='utf-8', newline='\n') as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(name, 'answered', sum(r['type'] != 'abstain' for r in out), '/', len(out), '| them:', dict(add))


build(g13, 'public_v13.jsonl')
build(g13b, 'public_v13b.jsonl')
