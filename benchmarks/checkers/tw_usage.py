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
    if not re.search(r"升級|更新", compact) or not re.search(r"重啟|重新啟動|重開", compact):
        return False, "missing upgrade or restart"
    # Keep the polarity of each action, including coordinated verbs inheriting
    # a single negative. A positive override must not hide behind an earlier ban.
    # Modifiers can separate a modal from its verb. Exclude compounds
    # locally, retaining the affirmative 可觀看 even though 可觀 is a word.
    polarity = (
        r"無法|不能|不可|不得|未能|暫停|停止|不開放|禁止|不會|可以|能夠|允許|"
        r"(?<!不)(?<!未)(?<!暫停)(?<!停止)開放(?=(?:使用者|網路|系統|平台|網站)?(?:登入|觀看|收看|瀏覽|觀賞|下載))|"
        r"(?<!無法)(?<!不能)(?<!不可)(?<!不得)(?<!未能)正常|"
        r"(?<![不無未勿許認儘盡即寧尚])可(?![以能靠見惜怕愛行取選用供疑惡恥笑悲憐貴口樂]|觀(?!看|賞))|"
        r"(?<![不無未勿功可效性技職體智萬全本潛動熱電光聲核風水太陽失低高])能(?![力夠量源見度幹耐手否])")
    blocked = False
    actions = set()
    for match in re.finditer(f"(?P<modal>{polarity})" + r"|登入|觀看|收看|瀏覽|觀賞|下載|[。！？]", compact):
        word = match.group()
        if word in "。！？":
            blocked = False
        elif match.lastgroup == "modal":
            blocked = word.startswith(("無", "不", "未", "暫", "停", "禁"))
        else:
            if not blocked:
                return False, "access, viewing and downloads must be unavailable"
            actions.add(word)
    if not {"登入", "下載"} <= actions or len(actions) < 3:
        return False, "missing affected action"
    stable = r"不(?:會|受|作|予|做|需|須|再)?(?:有任何|有所|被|進行|任何)?(?:變|改|更動|異動|調整|影響)|維持(?:原樣|不變|原狀)|保持不變|照舊"
    defaults = [clause for clause in re.split(r"[。！？；，,、;]", compact) if "預設" in clause]
    if not any(re.search(r"預設.{0,14}(?:" + stable + ")", clause) for clause in defaults):
        return False, "defaults must remain unchanged"
    reversal = re.compile(r"(?<!不)(?:會|將|將會|將被|會被)(?:改變|變更|更動|異動|調整|重設|重置|清除|還原)")
    if any(reversal.search(clause) for clause in defaults):
        return False, "defaults are reset or changed"
    if re.search(r"(?:不要|不必|取消|無須|不會|不用)(?:使用|進行)?(?:預設|重啟|重新啟動|升級)", compact):
        return False, "reversed announcement"
    return True, f"{len(compact)} characters, Taiwan terms present, facts kept"


if __name__ == "__main__":
    raise SystemExit(run(check))
