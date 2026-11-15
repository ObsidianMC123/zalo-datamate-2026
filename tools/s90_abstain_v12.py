"""12/11/2026: cau public v12 dang abstain, chia theo chu de tu khoa + biz.
  py -X utf8 tools\\s90_abstain_v12.py  -> logs\\s90_public_abstain_v12.txt
"""
import collections, json, pathlib, re, sys, unicodedata
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl  # noqa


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
    ('sanpham', r'san pham|mon|mat hang|ly |size|sku|ban chay'),
    ('doanhthu', r'doanh thu|dthu|bao nhieu tien|ban duoc'),
    ('don', r'don'),
]


def topic(q):
    a = A(q)
    for name, pat in TOPICS:
        if re.search(pat, a):
            return name
    return 'khac'


name = sys.argv[1] if len(sys.argv) > 1 else 'public_v12.jsonl'
qs = {q['id']: q for q in read_jsonl(pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test') / 'questions.jsonl')}
sub = read_jsonl(ROOT / 'submissions' / name)
out = []; ct = collections.Counter(); cbiz = collections.defaultdict(collections.Counter); bz = collections.Counter(); bza = collections.Counter()
for r in sub:
    q = qs[r['id']]; b = q['business_id'][-3:]; bz[b] += 1
    if r['type'] != 'abstain':
        continue
    bza[b] += 1
    t = topic(q['question']); ct[t] += 1; cbiz[t][b] += 1
    out.append(f"{t:9s} {b} {q['id']} {q.get('as_of_date', '')} | {q['question']}")
with open(ROOT / 'logs' / 's90_public_abstain_v12.txt', 'w', encoding='utf-8') as f:
    f.write(f'PUBLIC {name} abstain {sum(ct.values())}\n')
    f.write('biz abstain/tong: ' + ', '.join(f'{b}:{bza[b]}/{bz[b]}' for b in sorted(bz)) + '\n')
    for t, c in ct.most_common():
        f.write(f'{t:9s} {c:4d} {dict(cbiz[t].most_common())}\n')
    f.write('\n'.join(sorted(out)))
print('public abstain', sum(ct.values()), dict(ct.most_common()))
print('biz', {b: f'{bza[b]}/{bz[b]}' for b in sorted(bz)})
