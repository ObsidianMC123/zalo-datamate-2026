"""Viec 7 (01/11/2026): kiem tra tinh truoc khi build Docker (may anh KHONG co Docker).
1) Moi file .py trong datamate/ pipeline/ parse duoc voi ngu phap Python 3.11 (image python:3.11-slim).
2) Liet ke import ben thu ba -> phai co trong Dockerfile (hien chi pip install openpyxl).
3) Tim duong dan cung kieu Windows (C:\\, D:\\) trong code se chay trong container.
4) Cac file config ma code doc (config/*.json, config/vocab.txt) co ton tai."""
import ast, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
STD = set(sys.stdlib_module_names)
LOCAL = set()
files = [p for d in ('datamate', 'pipeline') for p in (ROOT / d).glob('*.py')]
for p in files:
    LOCAL.add(p.stem)
bad = 0
third = {}
for p in files:
    src = p.read_text(encoding='utf-8')
    try:
        tree = ast.parse(src, filename=str(p), feature_version=(3, 11))
    except SyntaxError as ex:
        print('SYNTAX(3.11)', p.name, ex); bad += 1; continue
    # PEP 701 (3.12+): f-string long nhau cung loai nhay -> 3.11 khong chay
    for m in re.finditer(r'f"[^"\n]*\{[^}\n]*"[^"\n]*"[^}\n]*\}', src):
        print('FSTRING-3.12?', p.name, m.group(0)[:80]); bad += 1
    for m in re.finditer(r"f'[^'\n]*\{[^}\n]*'[^'\n]*'[^}\n]*\}", src):
        print('FSTRING-3.12?', p.name, m.group(0)[:80]); bad += 1
    for n in ast.walk(tree):
        mods = []
        if isinstance(n, ast.Import):
            mods = [a.name.split('.')[0] for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            mods = [n.module.split('.')[0]]
        for m in mods:
            if m not in STD and m not in LOCAL and m != '__future__':
                third.setdefault(m, set()).add(p.name)
    for m in re.finditer(r'[A-Za-z]:\\\\[A-Za-z_]', src):
        line = src[:m.start()].count('\n') + 1
        print('WINPATH', p.name, line, src.splitlines()[line - 1].strip()[:90])
print('third-party imports:', {k: sorted(v) for k, v in third.items()})
for f in ('config/gate.json', 'config/vocab.txt'):
    print(f, 'OK' if (ROOT / f).exists() else 'MISSING')
print('files', len(files), 'problems', bad)
