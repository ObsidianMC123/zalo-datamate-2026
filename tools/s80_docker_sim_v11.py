"""Viec #1 (01/11/2026 23h): GIA LAP container cho code v11 (ban sao s28_docker_sim_v8.py 02/11/2026; ban goc s15_docker_sim.py, KHONG sua code du an).
Khac s15:
- so voi logs/v8_train.jsonl (hoac --ref), phan loai cau khac: do gate hay khac that
- --no-calendar: khong chep calendar.csv vao /data (thu truong hop BTC khong kem file nay)
- chup anh thu muc /data truoc/sau -> bat loi code ghi vao /data (tren Docker /data la read-only)
  py -X utf8 tools\\s80_docker_sim_v11.py --picks biz_104,biz_118,biz_124,biz_128 --tag a
"""
import argparse, collections, json, os, pathlib, shutil, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
TRAIN = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
ap = argparse.ArgumentParser()
ap.add_argument('--picks', default='biz_104,biz_118,biz_124,biz_128')
ap.add_argument('--ref', default=str(ROOT / 'logs' / 'v11_train.jsonl'))
ap.add_argument('--tag', default='a')
ap.add_argument('--no-calendar', action='store_true')
a = ap.parse_args()
SIM = pathlib.Path(r'D:\_dockersim_zalo_v11' + a.tag)
picks = a.picks.split(',')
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
    if f == 'calendar.csv' and a.no_calendar:
        continue
    if (TRAIN / f).exists():
        shutil.copy2(TRAIN / f, data / f)
qs = []
for l in open(TRAIN / 'questions.jsonl', encoding='utf-8'):
    q = json.loads(l)
    if q['business_id'] in rename:
        q['business_id'] = rename[q['business_id']]; qs.append(q)
qids = {q['id'] for q in qs}
gold = {g['id']: g for g in map(json.loads, open(TRAIN / 'answers.jsonl', encoding='utf-8')) if g['id'] in qids}
with open(data / 'questions.jsonl', 'w', encoding='utf-8', newline='\n') as f:
    for q in qs:
        f.write(json.dumps(q, ensure_ascii=False) + '\n')
for old, new in rename.items():
    shutil.copytree(TRAIN / 'data' / old, data / 'data' / new)


def snap(p):
    return {str(x.relative_to(p)): (x.stat().st_size, x.stat().st_mtime_ns) for x in p.rglob('*') if x.is_file()}


before = snap(data)
print('SIM', SIM, 'questions', len(qs), 'rename', rename, 'calendar', not a.no_calendar, 'files in /data', len(before))

out = SIM / 'result' / 'submission.jsonl'
(SIM / 'result' / 'logs').mkdir(parents=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8')
for k in [k for k in env if k.upper().startswith('DATAMATE_')]:
    env.pop(k, None)  # container khong set bien nao -> mac dinh
t = time.monotonic()
r = subprocess.run([sys.executable, '-X', 'utf8', 'pipeline/predict.py', '--split', str(data), '--cache', str(SIM / 'tmp' / 'dm_cache'),
                    '--out', str(out)], cwd=app, env=env, capture_output=True, text=True, encoding='utf-8')
(SIM / 'result' / 'logs' / 'run.log').write_text(r.stdout + r.stderr, encoding='utf-8')
print('exit', r.returncode, f'{time.monotonic() - t:.1f}s')
print((r.stdout + r.stderr)[-1200:])
if r.returncode:
    sys.exit(1)
after = snap(data)
print('/data bi ghi/sua/xoa:', len(set(after.items()) ^ set(before.items())), sorted(set(after) ^ set(before))[:5])
tb = (r.stdout + r.stderr).count('Traceback')
print('Traceback trong log:', tb)

sys.path.insert(0, str(ROOT / 'pipeline'))
from common import score  # noqa
rows = [json.loads(l) for l in open(out, encoding='utf-8') if l.strip()]
ids = [x['id'] for x in rows]
types = collections.Counter(x['type'] for x in rows)
okt = {'number', 'percent', 'string', 'list', 'table', 'date', 'boolean', 'abstain', 'unanswerable'}
print('rows', len(rows), '== questions', len(qs), '| unique ids', len(set(ids)) == len(ids), '| ids khop', set(ids) == qids,
      '| types', dict(types), '| bad types', [t for t in types if t not in okt])
st = collections.Counter(score(x, gold[x['id']]) for x in rows)
print('score', dict(st), 'PA %+.4f' % ((st['correct'] - st['wrong']) / len(rows)))

gate = json.loads((ROOT / 'config' / 'gate.json').read_text(encoding='utf-8'))['kinds']
ref = {d['id']: d for d in map(json.loads, open(a.ref, encoding='utf-8')) if d['id'] in qids}
cls = collections.Counter(); real = []
for x in rows:
    d = ref[x['id']]; p = d['pred']
    if (x['type'], x.get('answer')) == (p['type'], p.get('answer')):
        continue
    gated = x['type'] == 'abstain' and p['type'] != 'abstain' and not gate.get(d['kind'], {}).get('allowed')
    cls['do gate' if gated else 'khac THAT'] += 1
    if not gated:
        real.append((x['id'], d['kind'], p, {k: x.get(k) for k in ('type', 'answer')}))
print('khac voi chay thuong (%s):' % pathlib.Path(a.ref).name, dict(cls))
for z in real[:15]:
    print('  KHAC THAT', z)
