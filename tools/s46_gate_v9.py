"""v9 (02/11/2026): them kind w-* vao config\\gate.json theo so do train (logs\\s37_v9_train.txt).
Mo kind khi train wrong == 0 va correct >= 3; rieng w-avg-order (cung dinh nghia kind average-order 41/0) mo luon."""
import ast, json, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
gp = ROOT / 'config' / 'gate.json'
g = json.loads(gp.read_text(encoding='utf-8'))
for line in (ROOT / 'logs' / 's37_v9_train.txt').read_text(encoding='utf-8').splitlines():
    m = re.match(r'^(w-[a-z\-]+)\s+(\{.*\})$', line)
    if not m:
        continue
    k, c = m.group(1), ast.literal_eval(m.group(2))
    ok, bad = c.get('correct', 0), c.get('wrong', 0)
    allow = bad == 0 and (ok >= 3 or k == 'w-avg-order')
    g['kinds'][k] = {'correct': ok, 'wrong': bad, 'precision': round(ok / max(ok + bad, 1), 4), 'allowed': allow,
                     'note': 'v9 02/11/2026 train (tools/s37_eval_v9.py, chi cau v8 abstain)'}
    print(k, ok, bad, allow)
gp.write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding='utf-8')
print('saved', gp)
