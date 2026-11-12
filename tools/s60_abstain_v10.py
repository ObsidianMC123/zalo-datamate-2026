"""02/11/2026 (v11 tham do): cau v10 dang abstain (train + public), chia theo chu de tu khoa.
  py -X utf8 tools\\s60_abstain_v10.py  -> logs\\s60_*.txt
"""
import collections, json, pathlib, re, sys, unicodedata
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, score  # noqa


def A(s):
    s = unicodedata.normalize('NFD', s.lower()).replace('\u0111', 'd')
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn')


TOPICS = [
    ('tragop', r'tra gop|gop|ky han|lai suat|tra truoc'),
    ('baohanh', r'bao hanh'),
    ('maycu', r'may cu|thu cu|thu mua|doi may|len doi|tro gia|thu lai'),
    ('suaxe', r'phieu sua|sua xe|bien so|xe |tho |ky thuat vien|cong tho|tien cong|phu tung|bao duong|thay nhot'),
    ('loi', r'lai gop|loi|gia von|bien loi'),
    ('nhanvien', r'nhan vien|thu ngan|ca lam|ca sang|ca chieu|ca toi'),
    ('nhap', r'nhap|nha cung cap|ncc'),
    ('no', r'\bno\b|mua chiu|cong no'),
    ('ton', r'ton kho|ton|het han|date|lo '),
    ('giao', r'giao hang|ship|van chuyen'),
    ('huy', r'huy|tra hang|hoan'),
    ('khach', r'khach'),
]


def topic(q):
    a = A(q)
    for name, pat in TOPICS:
        if re.search(pat, a):
            return name
    return 'khac'


gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
tr = read_jsonl(ROOT / 'logs' / 'v9_train.jsonl')
tp = json.loads((ROOT / 'logs' / 's51_v10_train_preds.json').read_text(encoding='utf-8'))
out = []; ct = collections.Counter(); cbiz = collections.defaultdict(collections.Counter)
for r in tr:
    s = r['status']
    if s != 'abstain' and gate.get(r['kind'], {}).get('allowed'):
        continue
    if r['id'] in tp and gate.get(tp[r['id']][1], {}).get('allowed'):
        continue
    t = topic(r['question']); ct[t] += 1; cbiz[t][r['business_id'][-3:]] += 1
    out.append(f"{t:9s} {r['business_id'][-3:]} {r['id']} {r['as_of_date'] if 'as_of_date' in r else ''} {r['gold']['type']:8s} {json.dumps(r['gold'].get('answer'), ensure_ascii=False)[:70]:70s} | {r['question']}")
with open(ROOT / 'logs' / 's60_train_abstain.txt', 'w', encoding='utf-8') as f:
    f.write('TRAIN v10 abstain ' + str(sum(ct.values())) + '\n')
    for t, c in ct.most_common():
        f.write(f'{t:9s} {c:4d} {dict(cbiz[t].most_common())}\n')
    f.write('\n'.join(sorted(out)))
print('train', sum(ct.values()), dict(ct.most_common()))

qs = {q['id']: q for q in read_jsonl(pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test') / 'questions.jsonl')}
sub = read_jsonl(ROOT / 'submissions' / 'public_v10.jsonl')
out = []; ct = collections.Counter(); cbiz = collections.defaultdict(collections.Counter)
for r in sub:
    if r['type'] != 'abstain':
        continue
    q = qs[r['id']]; t = topic(q['question']); ct[t] += 1; cbiz[t][q['business_id'][-3:]] += 1
    out.append(f"{t:9s} {q['business_id'][-3:]} {q['id']} {q['as_of_date']} | {q['question']}")
with open(ROOT / 'logs' / 's60_public_abstain.txt', 'w', encoding='utf-8') as f:
    f.write('PUBLIC v10 abstain ' + str(sum(ct.values())) + '\n')
    for t, c in ct.most_common():
        f.write(f'{t:9s} {c:4d} {dict(cbiz[t].most_common())}\n')
    f.write('\n'.join(sorted(out)))
print('public', sum(ct.values()), dict(ct.most_common()))
