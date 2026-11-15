"""13/11/2026: grep rulebook (+README biz) theo regex tren chu da fold, in kem 2 dong ngu canh.
  py -X utf8 tools\\s127_rule_grep.py "<regex>" [file...]
"""
import re, sys, pathlib, unicodedata


def fold(x):
    s = str(x).replace('đ', 'd').replace('Đ', 'D')
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')
    return s.lower()


rx = re.compile(sys.argv[1])
files = sys.argv[2:] or [r'C:\Users\PC\Downloads\train\train\rulebook.md']
for f in files:
    L = pathlib.Path(f).read_text(encoding='utf-8').splitlines()
    print('=====', f, len(L))
    shown = set()
    for i, l in enumerate(L):
        if rx.search(fold(l)):
            for j in range(max(0, i - 1), min(len(L), i + 3)):
                if j not in shown:
                    shown.add(j); print(f'{j+1}: {L[j]}')
            print('--')
