"""Xem gold train cho cac ho cau nhieu thang (list / thang nao cao nhat / tang lien tuc / chenh lech)."""
import json, pathlib, re, sys, collections as C
ROOT = pathlib.Path(r'D:\workspacezalo')
sys.path.insert(0, str(ROOT / 'pipeline'))
from canon import canon  # noqa
rows = [json.loads(l) for l in open(ROOT / 'logs' / 'v5_train.jsonl', encoding='utf-8') if l.strip()]
FAM = {
    'list': r'lan luot|tung thang|moi thang|theo thu tu|thu tu thoi gian',
    'best_month': r'thang nao',
    'bool_up': r'tang lien tuc|luon cao hon|deu cao hon|cung cao hon|lai cao hon|phai (?:ko|khong)|dung (?:ko|khong)',
    'diff': r'len hay xuong|cao hay thap hon|hon kem|nhieu hay it hon|chenh',
}
for f, rx in FAM.items():
    hit = [r for r in rows if re.search(rx, canon(r['question']))]
    print(f'=== {f}: {len(hit)} cau, status', dict(C.Counter(r["status"] for r in hit)), 'gold', dict(C.Counter(r["gold"]["type"] for r in hit)))
    for r in hit[:14]:
        print('  ', r['status'][:2], r['kind'], '|', canon(r['question']), '|', json.dumps(r['gold'].get('answer'), ensure_ascii=False)[:70], '| asof', r.get('as_of_date', ''))
