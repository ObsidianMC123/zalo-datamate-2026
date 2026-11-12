# Test nhanh logic shard cua kaggle_vote.py V3 tren laptop voi backend DUMMY (khong chay model).
import json, random, subprocess, sys, os
ROOT = r'D:\workspacezalo'
W = r'D:\workspacezalo\logs\v3test'
os.makedirs(W, exist_ok=True)
ck = json.load(open(f'{ROOT}/logs/train_checkpoint.json', encoding='utf-8'))
ids = sorted(k for k, v in ck.items() if v['pred']['type'] != 'abstain'
             and v.get('kind') != 'empty-business-data' and v.get('business_id') != 'biz_129')
random.Random(11).shuffle(ids)
PER = 640
print('ANSWERED TRAIN', len(ids))
sh = []
for i in (0, 1):
    s = ids[i * PER:(i + 1) * PER]
    sh.append(set(s))
    json.dump({k: ck[k] for k in s}, open(f'{W}/ck_shard{i}.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('shard sizes', [len(x) for x in sh], 'overlap', len(sh[0] & sh[1]))
r = subprocess.run([sys.executable, '-X', 'utf8', 'pipeline/qwen_sql_vote.py', '--questions', r'C:\Users\PC\Downloads\train\train\questions.jsonl',
                    '--answers', r'C:\Users\PC\Downloads\train\train\answers.jsonl', '--cache', 'cache/train', '--ckpt', f'{W}/ck_shard0.json',
                    '--answered', '--limit', '20', '--backend', 'dummy', '--out', f'{W}/dummy0.jsonl'],
                   cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
print(r.returncode, r.stdout[-1500:], r.stderr[-1500:])
