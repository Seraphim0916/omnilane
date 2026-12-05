#!/usr/bin/env python3
"""Floor check for a rewrite into Taiwan usage. ARG is unused.

The source paragraph (item h-zh-tw-usage) is Traditional script with mainland-China IT terms. The rewrite must
drop every mainland term, use an accepted Taiwan term for each, keep the dated facts and the address
exactly, stay short and use no Simplified-only characters. It does not judge fluency.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import run  # noqa: E402

MAINLAND = ("用戶", "服務器", "軟件", "數據庫", "登錄", "網絡", "視頻", "信息", "默認")
TAIWAN_ANY_OF = (("使用者",), ("伺服器",), ("軟體",), ("資料庫",), ("登入",), ("網路",), ("影片", "視訊"), ("資訊", "訊息"), ("預設",))
FACTS = ("2027年3月8日", "23:00", "3月9日", "01:30", "help@example.com")
SIMPLIFIED_ONLY = set("这个们务软网络访问还说时应该为产关开发运维调试费请联户级设备数据库机标够现实际总结经过进没对会员单区转换")
MAX_CHARS = 140


def check(text, _arg):
    body = text.strip()
    compact = re.sub(r"\s+", "", body)
    left = [term for term in MAINLAND if term in body]
    if left:
        return False, "mainland terms left: " + ", ".join(left)
    missing = ["/".join(group) for group in TAIWAN_ANY_OF if not any(term in body for term in group)]
    if missing:
        return False, "Taiwan terms missing: " + ", ".join(missing)
    lost = [fact for fact in FACTS if fact not in body]
    if lost:
        return False, "facts lost: " + ", ".join(lost)
    simplified = sorted(SIMPLIFIED_ONLY & set(body))
    if simplified:
        return False, "simplified characters: " + "".join(simplified)
    if len(compact) > MAX_CHARS:
        return False, f"{len(compact)} characters exceeds {MAX_CHARS}"
    return True, f"{len(compact)} characters, Taiwan terms present, facts kept"


if __name__ == "__main__":
    raise SystemExit(run(check))
