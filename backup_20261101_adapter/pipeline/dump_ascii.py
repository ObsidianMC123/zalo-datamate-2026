import sys, unicodedata
a, b = int(sys.argv[1]), int(sys.argv[2])
def fold(s):
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").encode("ascii", "replace").decode()
for i, line in enumerate(open(r"D:\workspacezalo\logs\answered_dump.txt", encoding="utf-8")):
    if a <= i < b:
        p = line.rstrip("\n").split("|")
        print(p[0], p[2][-2:], p[3][2:], p[4], "|", fold(p[5]), "|", fold(p[6]))
