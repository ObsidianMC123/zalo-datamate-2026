# Kaggle GPU T4 x2: chay Qwen3-4B SQL-vote cho DataMate (KHONG chay tren laptop).
# GPU0: public_test (1000 cau, --all)  |  GPU1: train 400 cau luat dang abstain (de chon nguong agree)
import glob, os, pathlib, subprocess, sys, time, zipfile

W = '/kaggle/working'
hits = glob.glob('/kaggle/input/**/pipeline/qwen_sql_vote.py', recursive=True)
if hits:
    ROOT = str(pathlib.Path(hits[0]).parents[1])
else:
    zs = glob.glob('/kaggle/input/**/*.zip', recursive=True)
    print('ZIPS', zs)
    ROOT = '/kaggle/tmp/ws'
    os.makedirs(ROOT, exist_ok=True)
    zipfile.ZipFile(zs[0]).extractall(ROOT)
    inner = glob.glob(ROOT + '/**/pipeline/qwen_sql_vote.py', recursive=True)
    ROOT = str(pathlib.Path(inner[0]).parents[1])
print('ROOT', ROOT, sorted(os.listdir(ROOT)), flush=True)


def sh(c):
    r = subprocess.run(c, shell=True, capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-3000:], flush=True)
    return r


sh('nvidia-smi --query-gpu=index,name,memory.total --format=csv')
t = time.time()
sh(f'{sys.executable} -c "import vllm; print(\'VLLM\', vllm.__version__)" || {sys.executable} -m pip install -q vllm 2>&1 | tail -n 5')
# pip vllm keo torch len cu130 nhung torchaudio van cu128 -> transformers khong import duoc Qwen3 (loi lan chay v1)
sh(f'{sys.executable} -m pip uninstall -y -q torchaudio 2>&1 | tail -n 3')
sh(f'{sys.executable} -c "import vllm, torch, torchvision, transformers; print(\'VLLM\', vllm.__version__, \'TORCH\', torch.__version__, \'TV\', torchvision.__version__, \'TF\', transformers.__version__, torch.cuda.device_count())"')
sh(f'{sys.executable} -c "import transformers.models.qwen3.modeling_qwen3 as m; from vllm import LLM; print(\'SMOKE OK\', m.Qwen3ForCausalLM)"')
print('pip xong sau', round(time.time() - t), 's', flush=True)

# V3 (01/11/2026): do "VETO" - tren TRAIN, cau luat strict_v3 DA tra loi: Qwen dong y / khong dong y
# thi luat dung bao nhieu? Chia cau luat da tra loi lam 2 shard, moi GPU 1 shard (khong trung nhau).
import json, random
ck = json.load(open(f'{ROOT}/logs/train_checkpoint.json', encoding='utf-8'))
ids = sorted(k for k, v in ck.items() if v['pred']['type'] != 'abstain'
             and v.get('kind') != 'empty-business-data' and v.get('business_id') != 'biz_129')
random.Random(11).shuffle(ids)
PER = 640
print('ANSWERED TRAIN', len(ids), 'dung', 2 * PER, flush=True)
for i in (0, 1):
    sh_ids = ids[i * PER:(i + 1) * PER]
    json.dump({k: ck[k] for k in sh_ids}, open(f'{W}/ck_shard{i}.json', 'w', encoding='utf-8'), ensure_ascii=False)
JOBS = {
    f'ans{i}': (i, '--questions splits/train/questions.jsonl --answers splits/train/answers.jsonl '
                   f'--cache cache/train --ckpt {W}/ck_shard{i}.json --answered '
                   f'--out /kaggle/working/vote_answered{i}.jsonl')
    for i in (0, 1)
}


def launch(name, extra=''):
    gpu, args = JOBS[name]
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(gpu), PYTHONUNBUFFERED='1', VLLM_WORKER_MULTIPROC_METHOD='spawn')
    log = f'{W}/vote_{name}{extra.replace(" ", "").replace("-", "_")}.log'
    cmd = f'{sys.executable} pipeline/qwen_sql_vote.py {args} {extra} > {log} 2>&1'
    print('LAUNCH', name, 'GPU', gpu, cmd, flush=True)
    return subprocess.Popen(cmd, shell=True, cwd=ROOT, env=env), log


def tail(p, n=4):
    try:
        return ''.join(open(p, encoding='utf-8', errors='replace').readlines()[-n:])
    except Exception as e:
        return repr(e)


procs = {k: launch(k) for k in JOBS}
retried = set()
t0 = time.time()
while procs:
    time.sleep(60)
    for k in list(procs):
        p, log = procs[k]
        rc = p.poll()
        print(f'[{(time.time() - t0) / 60:.0f}m] {k} rc={rc} :: {tail(log, 2).strip()}', flush=True)
        if rc is None:
            continue
        del procs[k]
        if rc != 0 and k not in retried:
            print('LOI', k, '\n', tail(log, 40), flush=True)
            retried.add(k)
            sh(f'{sys.executable} -m pip install -q bitsandbytes 2>&1 | tail -n 3')
            procs[k] = launch(k, '--backend hf')

for f in sorted(glob.glob(W + '/*.log')):
    print('=====', f, '\n', tail(f, 30), flush=True)
sh('ls -la /kaggle/working; wc -l /kaggle/working/*.jsonl')
