"""v6 (01/11/2026 toi): chuan hoa tieng long / viet tat cua cau hoi ve dang ma luat hieu.
Chi dung lam FALLBACK: cau goc abstain -> thu lai voi cau da chuan hoa (common.predict_one).
Khong dung id, khong dung dap an. Dau ra la chuoi da bo dau (norm), luat va time parser deu norm lai.
"""
from __future__ import annotations
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "datamate"))
from datamate_rule_planner import norm  # noqa: E402

YY = r"(?:20)?(2[3-9])"

# (regex, thay the) - ap dung lan luot tren chuoi da norm
SUBS = [
    # tu viet tat chung
    (r"\b(?:bnhiu|bnhui|bnhieu|bnh|bao nhiu|bao nheiu|bao nhieuu)\b", "bao nhieu"),
    (r"^ (\d{1,2}) (20\d\d)\b", r" thang \1 \2"),
    (r"\bbn\b", "bao nhieu"),
    (r"\b(?:dc|dduoc|duco|duowc|duoc|dduowcj|dk)\b", "duoc"),
    (r"\bdh\b", "don hang"),
    (r"\b(?:dthu|doanh thu|dt)\b", "doanh thu"),
    (r"\b(?:hnay|hom ni|hum nay|homnay|hoom nay|bua nay)\b", "hom nay"),
    (r"\b(?:hqua|hum qua|bua qua|hoom qua|homq)\b", "hom qua"),
    (r"\b(?:trc|truowc)\b", "truoc"),
    (r"\b(?:nhut|nhat nhat)\b", "nhat"),
    (r"\bcaonhat\b", "cao nhat"),
    (r"\b(?:lne|lenn)\b", "len"),
    (r"\b(?:tog cog|tong cog|tog cong)\b", "tong cong"),
    (r"\b(?:trung bih|trung binhf|tb)\b", "trung binh"),
    (r"\bbin quan\b", "binh quan"),
    (r"\b(?:ngaynao|ngay mo|hom nao|bua nao|ngay naof)\b", "ngay nao"),
    (r"\b(?:bna|bn a)\b", "ban"),
    (r"\b(?:nhiu|nhieuu)\b", "nhieu"),
    (r"\b(?:tiem|(?<!binh )quan|shop mik|shop minh|shop|tiem minh)\b", "cua hang"),
    (r"\b(?:tieenf|tienf|tien f)\b", "tien"),
    (r"\b(?:hown|hon n)\b", "hon"),
    (r"\b(?:cungf ky|cug ky)\b", "cung ky"),
    (r"\b(?:mik|mk|minh|e|em|ad oi|ad|chi oi|be oi|cko|cho xin|nha|nhe|z|vay|ha|nhi|ta|a|roi|zay|ne|nhoa|thanks|rua|hen)\b", " "),
    # thang: t5 2025, th5/25, th 4 25, thg 3 -> "thang 5 2025"
    (r"\b(?:thang|thg|th|t)\s*(\d{1,2})\s+nam\s+(20\d\d)\b", r"thang \1 \2"),
    (r"\b(?:thg|th|t)\s*(\d{1,2})\b", r"thang \1"),
    (r"\bthang (\d{1,2}) " + YY + r"\b(?! \d)", r"thang \1 20\2"),
    (r"\b(?:tuan trc|tuan vua roi)\b", "tuan truoc"),
    (r"\b(?:th nay|thg nay|th ni|thang ni)\b", "thang nay"),
    # trung binh 1 don -> trung binh moi don
    (r"\b(?:trung binh|binh quan)(?: tren)? (?:1|mot|moi) (?:don hang|don|dh|bill|o do)\b", "trung binh moi don"),
    (r"\b(?:moi|1|mot) (?:don hang|don) (?:trung binh|binh quan)\b", "trung binh moi don"),
    (r"\b(?:trung binh|binh quan) (?:don hang|don)\b", "trung binh moi don"),
    (r"\bdoanh thu binh quan (?:tren )?(?:1|mot|moi) don hang\b", "trung binh moi don"),
    # nam nay tu 1 1 den het hom nay -> tu dau nam
    (r"\b(?:tu )?(?:ngay )?1 1 (?:nam nay )?(?:den|toi) (?:het )?(?:hom nay|nay)\b", "tu dau nam"),
    (r"\b(?:tu )?(?:dau thang nay|mung 1 thang nay|ngay 1 thang nay) (?:den|toi) (?:het )?hom nay\b", "thang nay"),
    (r"\b(?:tu )?dau nam (?:den|toi) (?:het )?(?:hom nay|nay)\b", "tu dau nam"),
    (r"\bnam nay tinh (?:toi|den) (?:het )?hom nay\b", "tu dau nam"),
]
_C = [(re.compile(a), b) for a, b in SUBS]


def canon(question: str) -> str:
    s = " " + norm(question) + " "
    for rx, rep in _C:
        s = rx.sub(rep, s)
    s = re.sub(r"\s+", " ", s).strip()
    # "tinh luon hom nay thi 7 ngay gan nhat" -> bo cum hom nay (7 ngay da gom hom nay)
    if re.search(r"\b\d{1,3} ngay (?:gan nhat|qua|vua qua)\b", s):
        s = re.sub(r"\b(?:tinh luon|ke ca|tinh ca|tinh) hom nay( thi)?\b", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
    # "ban duoc nhieu tien" (khong co 'nhat'/'hon') = hoi so tien
    s = re.sub(r"\b(duoc|ban) nhieu tien\b(?! (?:nhat|hon))", r"\1 bao nhieu tien", s)
    # "bao nhieu don" duoc hieu, "bao nhieu don hang"
    s = s.replace("bao nhieu bao nhieu", "bao nhieu")
    # norm() xoa ky tu '%' -> giu lai dau hieu hoi phan tram
    if "%" in str(question) and "phan tram" not in s:
        s += " phan tram"
    return s


if __name__ == "__main__":
    for t in ["hnay tiem ban dc bnhiu tien roi", "tinh luon hnay thi 7 ngay gan nhat quan co bnhiu don z",
              "th 4 25 ai mua nhieu don nhat", "6 2025 trung binh 1 don dem ve bao nhieu doanh thu",
              "tuan trc ca chieu dduowcj mi don tog cog zi ha", "Năm nay từ ngày 1/1 tới hết hôm nay dthu được bnhiu rồi?",
              "T11/2025 trung binh 1 don gia tri bao nhieu?", "hqua ban duoc nhieu tien z", "dau nam den hnay tong so dh bnhiu"]:
        print(t, "=>", canon(t))
