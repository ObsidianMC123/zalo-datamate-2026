"""v7 (01/11/2026): sinh config/vocab.txt = cac tu (bo dau) xuat hien >= 5 lan trong cau hoi TRAIN.
Dung cho pipeline/extra.py sua loi go telex (tieenf->tien, dduwowcj->duoc). Khong dung id, khong dung dap an."""
import json, collections, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'datamate'))
from datamate_rule_planner import norm  # noqa
split = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\PC\Downloads\train\train')
c = collections.Counter()
for l in open(split / 'questions.jsonl', encoding='utf-8'):
    if l.strip():
        c.update(norm(json.loads(l)['question']).split())
import re
base = {w for w, n in c.items() if n >= 5 and not w.isdigit()}
# bo chinh cac tu go telex sai pho bien (cuwar, hangf, tieenf, thangs...) khoi vocab
def telex(w):
    return re.sub(r'dd|uw|ow|aw|aa|ee|oo', lambda m: m.group(0)[0], w)
words = sorted(w for w in base if telex(w) == w and not (w[-1] in 'fsrxj' and w[:-1] in base))
(ROOT / 'config' / 'vocab.txt').write_text('\n'.join(words) + '\n', encoding='utf-8')
print('vocab', len(words))
