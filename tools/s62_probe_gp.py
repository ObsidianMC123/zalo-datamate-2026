"""02/11/2026 v11: vi sao profit.py khong ra cau nao -> in tung buoc."""
import json, pathlib, sys, re, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, db_for, canon, fix_typos  # noqa
import imports as I, profit as P  # noqa
IDS = sys.argv[1].split(',')
for split, cache in ((pathlib.Path(r'C:\Users\PC\Downloads\train\train'), ROOT / 'cache' / 'train_v4'),
                     (pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test'), ROOT / 'cache' / 'public_v4b')):
    gold = {g['id']: g for g in read_jsonl(split / 'answers.jsonl')} if (split / 'answers.jsonl').exists() else {}
    for q in read_jsonl(split / 'questions.jsonl'):
        if q['id'] not in IDS:
            continue
        db = db_for(split, q['business_id'], cache)
        s = fix_typos(canon(q['question']))
        src = I._src_dir(db)
        print('==', q['id'], q['business_id'], q['as_of_date'], '|', s, '| gold', gold.get(q['id'], {}).get('answer'))
        print('  src', src)
        tabs = [(t, cols, len(rows)) for t, cols, rows in I._tables(src, lambda t: True)] if src else []
        for t, cols, n in tabs:
            print('  tab', t, n, cols[:25])
        L = P._lines(src) if src else None
        print('  lines', None if L is None else len(L))
        try:
            print('  build', P.build_profit(q['question'], q['as_of_date'], db, canon, fix_typos))
        except Exception as e:
            print('  EXC', repr(e))
        db.close()
