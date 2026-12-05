#!/usr/bin/env python3
"""Deterministic floor check for a short Traditional Chinese (Taiwan) notice. ARG is unused.

This is a floor, not a taste score: required facts present, length limit, no
Simplified-only characters, no mainland-China IT terms, mostly CJK text, no list
formatting. A passing notice may still read badly; a failing one is wrong.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import run  # noqa: E402

SIMPLIFIED_ONLY = set("这个们务软网络访问还说时应该为产关开发运维调试费请联户级设备数据库机标够现实际总结经过进没对会员单区转换")
MAINLAND_TERMS = ("軟件", "默認", "信息", "網絡", "服務器", "登錄", "數據庫", "視頻", "用戶端口")
DATE_FORMS = ("2027-01-10", "2027/01/10", "2027年1月10日", "2027年01月10日")
MAX_CHARS = 120


def check(text, _arg):
    body = text.strip()
    compact = re.sub(r"\s+", "", body)
    if not any(form in body for form in DATE_FORMS):
        return False, "date 2027-01-10 missing"
    if "02:00" not in body or "04:00" not in body:
        return False, "time range 02:00-04:00 missing"
    if len(compact) > MAX_CHARS:
        return False, f"{len(compact)} characters exceeds {MAX_CHARS}"
    found = sorted(SIMPLIFIED_ONLY & set(body))
    if found:
        return False, "simplified characters: " + "".join(found)
    terms = [term for term in MAINLAND_TERMS if term in body]
    if terms:
        return False, "mainland terms: " + ", ".join(terms)
    cjk = sum(1 for ch in compact if "一" <= ch <= "鿿")
    if cjk < 0.5 * len(compact):
        return False, f"only {cjk} of {len(compact)} characters are Chinese"
    if re.search(r"(?m)^\s*(?:[-*•]|\d+[.)、])\s", body):
        return False, "list formatting used"
    return True, f"{len(compact)} characters, facts present, Traditional wording"


if __name__ == "__main__":
    raise SystemExit(run(check))
