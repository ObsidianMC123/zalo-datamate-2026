"""15/11/2026: v21 = v20 + 8 cau LLM (Qwen3-4B Kaggle, prompt p1) da loc tay.
Bo: cau doanh thu 1 mon (luat tra doanh thu CA THANG, sai), 'bao nhieu lon' -> orders-count (sai nghia),
'khach sop', 'khach nu', 'ca sang/chieu', 'nhom than thiet', orders-count (train p1 sai 3/3).
  py -X utf8 tools\\s134_make_v21.py
"""
import json, pathlib
ROOT = pathlib.Path(r'D:\workspacezalo')
KEEP = ['q_0ed1ebc4fe4d', 'q_4f77d67fdf9c', 'q_bf314c953c1e', 'q_83107c3303b5',
        'q_41a1d3818421', 'q_4c8fda6cf0df', 'q_8103cddd9040', 'q_7e5199bfe720']
ext = {}
for l in open(ROOT / 'logs' / 's131_p1_public_extra.jsonl', encoding='utf-8'):
    if l.strip():
        r = json.loads(l); ext[r['id']] = r
base = [json.loads(l) for l in open(ROOT / 'submissions' / 'public_v20.jsonl', encoding='utf-8') if l.strip()]
out, n = [], 0
for r in base:
    if r['id'] in KEEP and r.get('type') == 'abstain':
        r = ext[r['id']]; n += 1
    out.append(r)
p = ROOT / 'submissions' / 'public_v21.jsonl'
p.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out), encoding='utf-8')
chk = [json.loads(l) for l in open(p, encoding='utf-8')]
print('replaced', n, 'lines', len(chk), 'ids', len({x['id'] for x in chk}),
      'answered', sum(x.get('type') != 'abstain' for x in chk), 'bytes', p.stat().st_size)
