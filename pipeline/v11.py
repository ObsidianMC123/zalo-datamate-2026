"""v11 (02/11/2026): gom module moi, chay khi v10 abstain hoac kind v10 bi gate chan. Tat: set DATAMATE_V11=0
  gp11.py   : lai gop / hang loi nhat / lai rong (train 11 dung / 0 sai)          kind g-*
  repair.py : so sua xe (rulebook muc 6 Sua xe; train khong co)                  kind r-*
  phone.py  : cua hang dien thoai: tra gop, may cu, bao hanh (train khong co)   kind p-*
"""
from __future__ import annotations
import os
V11_OFF = os.environ.get("DATAMATE_V11", "1") == "0"
from gp11 import build_gp11  # noqa: E402
from repair import build_repair  # noqa: E402
from phone import build_phone  # noqa: E402

MODULES = [build_gp11, build_repair, build_phone]


def build_v11(question, as_of, db, canon, fix):
    for m in MODULES:
        try:
            r = m(question, as_of, db, canon, fix)
        except Exception:
            r = None
        if r:
            return r
    return None
