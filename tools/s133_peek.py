import json
t = open(r'D:\workspacezalo\logs\s131_eval.txt', encoding='utf-8').read().splitlines()
for l in t:
    if 'PUBLIC NEW' in l or 'WRONG' in l:
        print(l[:420])
