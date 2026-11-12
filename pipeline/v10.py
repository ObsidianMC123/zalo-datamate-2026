"""v10 (02/11/2026): gom cac module moi, chi chay khi v9 abstain. Tat: set DATAMATE_V10=0"""
from __future__ import annotations
import os
V10_OFF = os.environ.get("DATAMATE_V10", "1") == "0"
from imports import build_v10 as _imports  # noqa: E402
from debt import build_debt as _debt  # noqa: E402
from profit import build_profit as _profit  # noqa: E402

MODULES = [_imports, _debt, _profit]


def build_v10(question, as_of, db, canon, fix):
    for m in MODULES:
        try:
            r = m(question, as_of, db, canon, fix)
        except Exception:
            r = None
        if r:
            return r
    return None
