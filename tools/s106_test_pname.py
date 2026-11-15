"""12/11/2026: thu nhanh gop ten mat hang (DATAMATE_PNAME) tren 3 biz train, cache rieng cache\\tmp_pname.
So dung/sai theo kind giua log v12_train.jsonl (cu) va chay lai (moi) cho cac biz nay."""
import collections, json, pathlib, shutil, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'pipeline'), str(ROOT / 'datamate')]
from common import read_jsonl, db_for, predict_one, score, norm  # noqa
print('norm test:', norm('Đậu Ăn SINH TỐ'))
TR = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
BIZ = sys.argv[1:] or ['biz_104', 'biz_109', 'biz_116']
cache = ROOT / 'cache' / 'tmp_pname'
gold = {r['id']: r for r in read_jsonl(TR / 'answers.jsonl')}
old = {r['id']: r for r in map(json.loads, open(ROOT / 'logs' / 'v12_train.jsonl', encoding='utf-8'))}
gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
chg = collections.Counter()
for b in BIZ:
    db = db_for(TR, b, cache)
    for q in read_jsonl(TR / 'questions.jsonl'):
        if q['business_id'] != b:
            continue
        p, k, i = predict_one(q, db)
        if p['type'] != 'abstain' and not gate.get(k, {}).get('allowed'):
            p = {'type': 'abstain'}
        s = score(p, gold[q['id']])
        o = old[q['id']]
        os_ = o['status'] if gate.get(o['kind'], {}).get('allowed') or o['status'] == 'abstain' else 'abstain'
        if s != os_:
            chg[(os_, s)] += 1
            print(f"  {os_}->{s} {k} pred={p.get('answer')} gold={gold[q['id']].get('answer')} | {q['question']}")
    db.close()
print('thay doi (cu->moi, da gate):', dict(chg))
