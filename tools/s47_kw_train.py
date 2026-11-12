"""02/11/2026 v10: dem tu khoa trong cau train v9 abstain/sai vs public v9 abstain."""
import collections, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, canon  # noqa
KW = {
 'may cu': r'may cu|dien thoai cu', 'tra gop': r'tra gop|\bgop\b|ky gop|qua han', 'bao hanh': r'bao hanh',
 'luot xe': r'luot xe|\bxe\b', 'tho': r'\btho\b', 'nhap/ncc': r'nhap|ncc|nha cung cap|danh hang|cat hang',
 'tuoi no': r'tuoi no|qua \d+ ngay|hon \d+ ngay', 'con no': r'\bno\b', 'nhom+top': r'nhom .*(nao|nhieu nhat)',
 'nhom+qty': r'nhom .*(ly|dia|chai|goi|lon|kg)', 'than thiet': r'than thiet', 'khach nu': r'khach nu|khach nam',
 'duong': r'\bduong\b|\bo [A-Z]', 'nhan vien': r'nhan vien|\bnv\b|nhan dien', 'giao': r'giao', 'bim': r'\bbim\b',
 'loi/von': r'\bloi\b|lai gop|chi phi|gia von', 'ship/voucher/diem': r'ship|voucher|diem', 'khong ban': r'khong ban|hok ban|e\b',
 'nhieu don nhat': r'nhieu don nhat|nhieu\s*don nhat', 'thanh vien': r'thanh vien', 'gio cao diem': r'gio cao diem|may gio',
 'dong may/hang': r'dong may|hang nao|dong xe',
}
def cat(s):
    return [k for k, p in KW.items() if re.search(p, s)]
tr = read_jsonl(ROOT / 'logs' / 'v9_train.jsonl')
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
ct = collections.Counter(); samples = collections.defaultdict(list)
for r in tr:
    ab = r['status'] == 'abstain' or not gate.get(r['kind'], {}).get('allowed')
    if not ab:
        continue
    s = canon(r['question'])
    for k in cat(s):
        ct[k] += 1
        if len(samples[k]) < 4:
            samples[k].append(f"{r['business_id'][-3:]} {r['gold']['type']}={json.dumps(r['gold'].get('answer'), ensure_ascii=False)[:30]} | {r['question'][:90]}")
ck = json.loads((ROOT / 'logs' / 'public_test_checkpoint.json').read_text(encoding='utf-8'))
sub = {r['id']: r for r in read_jsonl(ROOT / 'submissions' / 'public_v9.jsonl')}
cp = collections.Counter()
for qid, c in ck.items():
    if sub[qid]['type'] == 'abstain':
        for k in cat(canon(c['question'])):
            cp[k] += 1
for k in KW:
    print(f"{k:18s} train_ab={ct[k]:4d} public_ab={cp[k]:4d}")
    for x in samples[k][:3]:
        print('     ', x)
