"""Viec 7 (01/11/2026): GIA LAP container (may anh khong co Docker) + chay thu tren cua hang LA.
- Chi chep dung nhung gi Dockerfile COPY: datamate/ pipeline/ config/ (+ docker/predict.sh) vao SIM\\app.
- Tao SIM\\data giong /data: questions.jsonl + data/<biz>/ voi biz id DOI TEN (store_x01..) -> code khong the dua vao id.
- Chay predict.py y nhu predict.sh (--split data --cache tmp --out result/submission.jsonl), cache moi tinh.
- Kiem: 1 dong/cau, id khong trung, type hop le; cham voi gold; so voi logs/v7_train.jsonl cung cau (phai GIONG HET).
  py -X utf8 tools\\s15_docker_sim.py [biz_104,biz_118,biz_124,biz_128]"""
import collections, json, os, pathlib, shutil, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
TRAIN = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
SIM = pathlib.Path(r'D:\_dockersim_zalo')
picks = (sys.argv[1] if len(sys.argv) > 1 else 'biz_104,biz_118,biz_124,biz_128').split(',')
rename = {b: f'store_x{i + 1:02d}' for i, b in enumerate(picks)}

if SIM.exists():
    shutil.rmtree(SIM)
app, data = SIM / 'app', SIM / 'data'
ign = shutil.ignore_patterns('__pycache__', '*.bak*', '*.pyc')
for d in ('datamate', 'pipeline', 'config'):
    shutil.copytree(ROOT / d, app / d, ignore=ign)
shutil.copy2(ROOT / 'docker' / 'predict.sh', app / 'predict.sh')
(app / 'logs').mkdir(parents=True)
(data / 'data').mkdir(parents=True)
for f in ('calendar.csv', 'rulebook.md'):
    if (TRAIN / f).exists():
        shutil.copy2(TRAIN / f, data / f)
qs, gold = [], {}
for l in open(TRAIN / 'questions.jsonl', encoding='utf-8'):
    q = json.loads(l)
    if q['business_id'] in rename:
        old = q['business_id']; q['business_id'] = rename[old]; q['_old'] = old; qs.append(q)
gold = {g['id']: g for g in map(json.loads, open(TRAIN / 'answers.jsonl', encoding='utf-8')) if g['id'] in {q['id'] for q in qs}}
with open(data / 'questions.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for q in qs:
        f.write(json.dumps({k: v for k, v in q.items() if k != '_old'}, ensure_ascii=False) + '\n')
for old, new in rename.items():
    shutil.copytree(TRAIN / 'data' / old, data / 'data' / new)
print('SIM', SIM, 'questions', len(qs), 'rename', rename)

out = SIM / 'result' / 'submission.jsonl'
(SIM / 'result' / 'logs').mkdir(parents=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8')
t = time.monotonic()
r = subprocess.run([sys.executable, '-X', 'utf8', 'pipeline/predict.py', '--split', str(data), '--cache', str(SIM / 'tmp' / 'dm_cache'),
                    '--out', str(out)], cwd=app, env=env, capture_output=True, text=True, encoding='utf-8')
(SIM / 'result' / 'logs' / 'run.log').write_text(r.stdout + r.stderr, encoding='utf-8')
print('exit', r.returncode, f'{time.monotonic() - t:.1f}s')
print((r.stdout + r.stderr)[-1500:])
if r.returncode:
    sys.exit(1)

sys.path.insert(0, str(ROOT / 'pipeline'))
from common import score  # noqa
rows = [json.loads(l) for l in open(out, encoding='utf-8') if l.strip()]
ids = [x['id'] for x in rows]
types = collections.Counter(x['type'] for x in rows)
okt = {'number', 'percent', 'string', 'list', 'table', 'date', 'boolean', 'abstain', 'unanswerable'}
print('rows', len(rows), '== questions', len(qs), '| unique ids', len(set(ids)) == len(ids), '| types', dict(types),
      '| bad types', [t for t in types if t not in okt])
st = collections.Counter(score(x, gold[x['id']]) for x in rows)
print('score', dict(st), 'PA %+.4f' % ((st['correct'] - st['wrong']) / len(rows)))
ref = {d['id']: d['pred'] for d in map(json.loads, open(ROOT / 'logs' / 'v7_train.jsonl', encoding='utf-8')) if d['id'] in gold}
diff = [x['id'] for x in rows if (x['type'], x.get('answer')) != (ref[x['id']]['type'], ref[x['id']].get('answer'))]
print('khac voi chay thuong (logs/v7_train.jsonl):', len(diff), diff[:10])
