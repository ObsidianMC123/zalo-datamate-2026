import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
kinds = sys.argv[1].split(',')
n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
seen = {}
for l in open(ROOT / 'logs' / 'v8_train.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if r['kind'] in kinds and r['status'] == 'correct' and seen.get(r['kind'], 0) < n:
        seen[r['kind']] = seen.get(r['kind'], 0) + 1
        print(r['kind'], '|', r['question'], '|', r['gold']['answer'], '|', str(r['info'])[:700])
