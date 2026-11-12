"""v11: kiem tra du lieu phone.load (dev_014): so don, so dong loi, khach tra khop cong thuc, tra gop."""
import collections, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
import phone as P  # noqa
d = P.load(sys.argv[1])
O = d['orders']
print('orders', len(O), 'ret', sum(o['ret'] for o in O.values()), 'trade', len(d['trade']), 'inst', len(d['inst']), 'warr', len(d['warr']), 'bad', d['bad'])
tr = collections.defaultdict(float)
for t in d['trade']:
    tr[t['stt']] += t['gia']
bad = [o for o in O.values() if o['pay'] in (None, 'BAD') or abs(sum(l['am'] for l in o['lines']) - o['bot'] - tr[o['stt']] - o['pay']) > 1]
print('pay mismatch', len(bad))
for o in bad[:15]:
    print('  ', o['stt'], o['day'], sum(l['am'] for l in o['lines']), o['bot'], tr[o['stt']], o['pay'], o['note'], [(l['name'], l['sl'], l['am']) for l in o['lines']])
inst = d['inst']
print('inst ok principal==n*gop', sum(1 for c in inst if abs(c['gia'] - c['tt'] - c['n'] * c['gop']) < 1), 'of', len(inst))
for c in inst[:3]:
    print(c['cust'], c['day'], c['gia'], c['tt'], c['n'], c['gop'], c['hd'], c['pays'], [P._due(c, i) for i in range(1, c['n'] + 1)], P._amts(c))
odd = [c for c in inst if abs(c['gia'] - c['tt'] - c['n'] * c['gop']) >= 1]
for c in odd[:5]:
    print('ODD', c['cust'], c['gia'], c['tt'], c['n'], c['gop'], sum(v for _, v in c['pays']))
# tra gop co trung khop so ban (STT) khong
print('inst stt in orders', sum(1 for c in inst if c['stt'] in O), 'pay-of-inst-order == gia?', sum(1 for c in inst if c['stt'] in O and abs((O[c['stt']]['pay'] or 0) - c['gia']) < 1))
