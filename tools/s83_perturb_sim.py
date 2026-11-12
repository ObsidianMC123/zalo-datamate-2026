"""Viec #1 (12/11/2026): THU FILE LA - gia lap container v11 nhu s80_docker_sim_v11.py nhung lam BIEN DANG file du lieu
cua cac biz train truoc khi chay, roi so voi ban KHONG bien dang (variant none) chay cung harness.
Muc dich: dem moi kieu bien dang lam cau DUNG -> ABSTAIN (mat diem, chap nhan) hay -> SAI (bi tru, phai sua).
KHONG sua code du an. Du lieu goc train chi DOC.
  py -X utf8 tools\\s83_perturb_sim.py --variants none,hdr_upper,hdr_nodiac,hdr_space,sheet_rev,fname,date_str
Ket qua: logs\\s83_perturb_<variant>.json (+ tong hop logs\\s83_perturb_summary.txt)
"""
import argparse, collections, csv, datetime, json, os, pathlib, shutil, subprocess, sys, time, unicodedata
import openpyxl

ROOT = pathlib.Path(__file__).resolve().parents[1]
TRAIN = pathlib.Path(r'C:\Users\PC\Downloads\train\train')
ap = argparse.ArgumentParser()
ap.add_argument('--picks', default='biz_104,biz_118,biz_124,biz_128')
ap.add_argument('--variants', default='none,hdr_upper,hdr_nodiac,hdr_space,sheet_rev,fname,date_str')
ap.add_argument('--simroot', default=r'D:\_dockersim_zalo_s83')
a = ap.parse_args()
picks = a.picks.split(',')
rename = {b: f'store_x{i + 1:02d}' for i, b in enumerate(picks)}
sys.path.insert(0, str(ROOT / 'pipeline'))
from common import score  # noqa


def nodiac(s):
    s = s.replace('đ', 'd').replace('Đ', 'D')
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


EN = [('so luong', 'Qty'), ('thanh tien', 'Amount'), ('don gia', 'Unit Price'), ('trang thai', 'Status'),
      ('ma hoa don', 'Invoice No'), ('ma don', 'Order ID'), ('ten hang', 'Item Name'), ('khach hang', 'Customer'),
      ('ngay', 'Date'), ('tien', 'Money')]


def to_en(s):
    k = ' '.join(''.join(c if c.isalnum() else ' ' for c in nodiac(s).lower()).split())
    for vi, en in EN:
        if vi in k:
            return en
    return s


HDR = {'hdr_upper': lambda s: s.upper(), 'hdr_nodiac': nodiac, 'hdr_space': lambda s: ' ' + s.replace(' ', '  ') + ' ',
       'hdr_en': to_en}


def header_row(rows):
    """dong dau tien (trong 15 dong) co >= 2 o chuoi -> coi la header"""
    for i, r in enumerate(rows[:15]):
        if sum(isinstance(v, str) and v.strip() != '' for v in r) >= 2:
            return i
    return None


def perturb_xlsx(p, v):
    wb = openpyxl.load_workbook(p)
    n = 0
    if v in HDR:
        for ws in wb.worksheets:
            rows = [[c.value for c in r] for r in ws.iter_rows(min_row=1, max_row=15)]
            h = header_row(rows)
            if h is None:
                continue
            for c in ws[h + 1]:
                if isinstance(c.value, str) and c.value.strip():
                    c.value = HDR[v](c.value); n += 1
    elif v == 'sheet_rev':
        wb._sheets.reverse()
        ws = wb.create_sheet('Ghi chu', 0)
        ws['A1'] = 'Xuat tu phan mem'; ws['A2'] = 'Nguoi xuat: admin'
        wb.active = 0; n = len(wb._sheets)
    elif v in ('date_str', 'date_us'):
        f = '%d/%m/%Y' if v == 'date_str' else '%m/%d/%Y'
        for ws in wb.worksheets:
            for r in ws.iter_rows():
                for c in r:
                    if isinstance(c.value, datetime.datetime):
                        c.value = c.value.strftime(f + ' %H:%M' if (c.value.hour or c.value.minute) else f); n += 1
                    elif isinstance(c.value, datetime.date):
                        c.value = c.value.strftime(f); n += 1
    wb.save(p)
    return n


def perturb_csv(p, v):
    raw = p.read_bytes()
    enc = 'utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8'
    rows = list(csv.reader(raw.decode(enc).splitlines()))
    n = 0
    if v in HDR and rows:
        h = header_row(rows)
        if h is not None:
            rows[h] = [HDR[v](x) if x.strip() else x for x in rows[h]]; n = len(rows[h])
    elif v in ('date_str', 'date_us'):
        out_f = '%d/%m/%Y' if v == 'date_str' else '%m/%d/%Y'
        for r in rows:
            for j, x in enumerate(r):
                for f in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d'):
                    try:
                        d = datetime.datetime.strptime(x.strip(), f)
                    except ValueError:
                        continue
                    r[j] = d.strftime(out_f + ' %H:%M' if f.endswith('%S') else out_f); n += 1
                    break
    with open(p, 'w', encoding=enc, newline='') as f:
        csv.writer(f).writerows(rows)
    return n


def build(v):
    sim = pathlib.Path(a.simroot) / v
    if sim.exists():
        shutil.rmtree(sim)
    app, data = sim / 'app', sim / 'data'
    ign = shutil.ignore_patterns('__pycache__', '*.bak*', '*.pyc')
    for d in ('datamate', 'pipeline', 'config'):
        shutil.copytree(ROOT / d, app / d, ignore=ign)
    (app / 'logs').mkdir(parents=True)
    (data / 'data').mkdir(parents=True)
    for f in ('calendar.csv', 'rulebook.md'):
        if (TRAIN / f).exists():
            shutil.copy2(TRAIN / f, data / f)
    qs = []
    for l in open(TRAIN / 'questions.jsonl', encoding='utf-8'):
        q = json.loads(l)
        if q['business_id'] in rename:
            q['business_id'] = rename[q['business_id']]; qs.append(q)
    with open(data / 'questions.jsonl', 'w', encoding='utf-8', newline='\n') as f:
        for q in qs:
            f.write(json.dumps(q, ensure_ascii=False) + '\n')
    touched = collections.Counter()
    for old, new in rename.items():
        dst = data / 'data' / new
        shutil.copytree(TRAIN / 'data' / old, dst)
        for p in sorted(dst.iterdir()):
            if v == 'none' or p.suffix.lower() == '.md':
                continue
            if v == 'fname':
                p.rename(p.with_name('Export_' + nodiac(p.stem).lower().replace(' ', '_') + p.suffix)); touched[new] += 1
            elif p.suffix.lower() == '.xlsx':
                touched[new] += perturb_xlsx(p, v)
            elif p.suffix.lower() == '.csv':
                touched[new] += perturb_csv(p, v)
    return sim, data, qs, dict(touched)


def run(v):
    t0 = time.monotonic()
    sim, data, qs, touched = build(v)
    tb = time.monotonic() - t0
    out = sim / 'result' / 'submission.jsonl'
    (sim / 'result' / 'logs').mkdir(parents=True)
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    for k in [k for k in env if k.upper().startswith('DATAMATE_')]:
        env.pop(k, None)
    t = time.monotonic()
    r = subprocess.run([sys.executable, '-X', 'utf8', 'pipeline/predict.py', '--split', str(data), '--cache',
                        str(sim / 'tmp' / 'dm_cache'), '--out', str(out)], cwd=sim / 'app', env=env,
                       capture_output=True, text=True, encoding='utf-8')
    log = r.stdout + r.stderr
    (sim / 'result' / 'logs' / 'run.log').write_text(log, encoding='utf-8')
    res = {'variant': v, 'exit': r.returncode, 'build_s': round(tb, 1), 'run_s': round(time.monotonic() - t, 1),
           'traceback': log.count('Traceback'), 'touched': touched, 'n': len(qs)}
    if r.returncode == 0:
        qids = {q['id'] for q in qs}
        gold = {g['id']: g for g in map(json.loads, open(TRAIN / 'answers.jsonl', encoding='utf-8')) if g['id'] in qids}
        rows = [json.loads(l) for l in open(out, encoding='utf-8') if l.strip()]
        res['rows'] = len(rows)
        res['status'] = {x['id']: score(x, gold[x['id']]) for x in rows}
        res['pred'] = {x['id']: [x['type'], x.get('answer')] for x in rows}
        biz = {q['id']: q['business_id'] for q in qs}
        res['biz'] = biz
    else:
        res['tail'] = log[-1500:]
    (ROOT / 'logs' / f's83_perturb_{v}.json').write_text(json.dumps(res, ensure_ascii=False), encoding='utf-8')
    return res


summary = []
results = {}
_bp = ROOT / 'logs' / 's83_perturb_none.json'
if 'none' not in a.variants.split(',') and _bp.exists():  # dung lai baseline da chay
    results['none'] = json.loads(_bp.read_text(encoding='utf-8'))
    _st = collections.Counter(results['none']['status'].values())
    results['none']['_pa'] = (_st['correct'] - _st['wrong']) / results['none']['n']
SUMF = ROOT / 'logs' / ('s83_perturb_summary.txt' if 'none' in a.variants.split(',') else 's83_perturb_summary2.txt')
for v in a.variants.split(','):
    res = run(v)
    results[v] = res
    st = collections.Counter(res.get('status', {}).values())
    pa = (st['correct'] - st['wrong']) / max(1, res['n'])
    line = f"{v:11s} exit={res['exit']} tb={res['traceback']} build={res['build_s']}s run={res['run_s']}s touched={res['touched']} {dict(st)} PA={pa:+.4f}"
    base = results.get('none')
    if base and v != 'none' and res.get('status'):
        tr = collections.Counter((base['status'][i], res['status'][i]) for i in res['status'])
        tr = {f'{x}->{y}': c for (x, y), c in tr.items() if x != y}
        perbiz = collections.Counter()
        for i, s in res['status'].items():
            if s == 'wrong' and base['status'][i] != 'wrong':
                perbiz[res['biz'][i]] += 1
        line += f"\n            doi so voi none: {tr} | SAI MOI theo biz: {dict(perbiz)} | delta PA={(pa - base['_pa']):+.4f}"
    res['_pa'] = pa
    print(line, flush=True)
    summary.append(line)
    SUMF.write_text('\n'.join(summary) + '\n', encoding='utf-8')
print('[S83-DONE]')
