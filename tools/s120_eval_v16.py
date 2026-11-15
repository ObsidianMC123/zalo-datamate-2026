"""13/11/2026 v16: do pipeline/v16.py (viet lai cau). Cau bi anh huong = cau co it nhat 1 rewrite.
  py -X utf8 tools\\s120_eval_v16.py [list] > logs\\s120_eval_v16.txt
"""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from v16 import rewrites  # noqa
import s118_lib  # noqa

if len(sys.argv) > 1 and sys.argv[1] == 'list':
    from common import read_jsonl
    for sp in (s118_lib.TR, s118_lib.PUB):
        n = 0
        for q in read_jsonl(sp / 'questions.jsonl'):
            r = rewrites(q['question'])
            if r:
                n += 1
                print(sp.name, q['id'], '|', q['question'], '=>', [(a, t) for a, _, t in r])
        print(sp.name, 'TOTAL', n)
    sys.exit()
s118_lib.main(lambda q: bool(rewrites(q)), 's120_v16_public.json')
