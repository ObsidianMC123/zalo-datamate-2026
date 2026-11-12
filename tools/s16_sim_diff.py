"""Viec 7: soi cac cau ma ban gia lap container (cache moi, biz doi ten) tra khac chay thuong."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import score  # noqa
SIM = pathlib.Path(r'D:\_dockersim_zalo')
sim = {x['id']: x for x in map(json.loads, open(SIM / 'result' / 'submission.jsonl', encoding='utf-8'))}
ck = json.loads((SIM / 'app' / 'logs' / 'data_checkpoint.json').read_text(encoding='utf-8'))
ref = {d['id']: d for d in map(json.loads, open(ROOT / 'logs' / 'v7_train.jsonl', encoding='utf-8')) if d['id'] in sim}
for i, x in sim.items():
    r = ref[i]
    if (x['type'], x.get('answer')) != (r['pred']['type'], r['pred'].get('answer')):
        print(i, r['business_id'], '|', r['question'])
        print('   sim :', ck[i]['kind'], json.dumps(x.get('answer'), ensure_ascii=False)[:80], score(x, r['gold']), str(ck[i]['info'])[:60])
        print('   ref :', r['kind'], json.dumps(r['pred'].get('answer'), ensure_ascii=False)[:80], r['status'], str(r['info'])[:60])
        print('   gold:', json.dumps(r['gold'].get('answer'), ensure_ascii=False)[:80])
