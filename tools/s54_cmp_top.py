import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline')); sys.path.insert(0, str(ROOT / 'datamate'))
from common import read_jsonl, score  # noqa
P = json.loads((ROOT / 'logs' / 's51_v10_train_preds.json').read_text(encoding='utf-8'))
G = {g['id']: g for g in read_jsonl(r'C:\Users\PC\Downloads\train\train\answers.jsonl')}
for qid, (p, k) in P.items():
    if k == sys.argv[1] and score(p, G[qid]) != 'correct':
        print(qid, 'P', p['answer']['rows'] if isinstance(p['answer'], dict) else p['answer'])
        print('   G', G[qid]['answer']['rows'] if isinstance(G[qid]['answer'], dict) else G[qid]['answer'])
