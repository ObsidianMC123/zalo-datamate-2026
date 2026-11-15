"""13/11/2026: grep cau train+public (da fold) theo regex, in gold day du.
  py -X utf8 tools\\s126_grep_full.py "<regex>" [train|public|both]
"""
import json, re, sys, pathlib, unicodedata
T = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
P = pathlib.Path(r'C:\Users\PC\Downloads\public_test\public_test')


def fold(x):
    s = str(x).replace('đ', 'd').replace('Đ', 'D')
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', s.lower())


def rd(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


rx = re.compile(sys.argv[1]); which = sys.argv[2] if len(sys.argv) > 2 else 'both'
if which in ('train', 'both'):
    gold = {g['id']: g for g in rd(T / 'answers.jsonl')}
    v = {d['id']: d for d in rd(r'D:\workspacezalo\logs\v14_train.jsonl')}
    n = 0
    for q in rd(T / 'questions.jsonl'):
        if rx.search(fold(q['question'])):
            n += 1; g = gold[q['id']]
            print('T', q['id'], q['business_id'], q['as_of_date'], '|', q['question'])
            print('     GOLD', g.get('type'), json.dumps(g.get('answer'), ensure_ascii=False)[:400], '| v14', v.get(q['id'], {}).get('status'), v.get(q['id'], {}).get('kind'))
    print('TRAIN TOTAL', n)
if which in ('public', 'both'):
    sub = {d['id']: d for d in rd(r'D:\workspacezalo\submissions\public_v17.jsonl')}
    n = 0
    for q in rd(P / 'questions.jsonl'):
        if rx.search(fold(q['question'])):
            n += 1
            print('P', q['id'], q['business_id'], q['as_of_date'], '|', q['question'], '| v17', json.dumps(sub[q['id']].get('answer'), ensure_ascii=False)[:100] if sub[q['id']]['type'] != 'abstain' else 'ABSTAIN')
    print('PUBLIC TOTAL', n)
