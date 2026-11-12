import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import canon, fix_typos  # noqa
for q in sys.argv[1:]:
    print(repr(fix_typos(canon(q))))
