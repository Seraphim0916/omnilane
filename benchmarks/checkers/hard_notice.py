"""Reads the Taiwan delivery notice of X08: which number belongs to which crop, which date to which event.

It checks facts and hard writing rules only. It does not judge style. Any text is safe input: a date that
does not exist is a wrong date, not an error.
"""
from datetime import date
import re
import unicodedata

from tw_usage import SIMPLIFIED_ONLY

SIMPLIFIED = SIMPLIFIED_ONLY | set("谢贵场盘货蓝补认齐烦数让预两点约诉订")
INTERNAL = r"發芽|保養|盤點|主管|停止上班|派車|沒有車|品質不佳"
MAINLAND = r"信息|質量|視頻|默認|快遞|發貨|反饋|郵箱|激活|渠道"
WEEK = "一二三四五六日"
WEEKDAY = r"(?:星期|週|周|禮拜)([一二三四五六日天])"
DATE = re.compile(rf"(?:{WEEKDAY}[(,]?)?(?<!\d)(?:(\d{{3,4}})[年/.-])?(\d{{1,2}})[月/.-](\d{{1,2}})(?!\d)[日號]?(?![盤株])"
                  rf"(?:[(,]?{WEEKDAY}\)?|\(([一二三四五六日天])\))?")
TIME = re.compile(r"(上午|早上|中午|下午|傍晚|晚上)?(\d{1,2})(?::(\d\d)|[時點](半)?(?!間))(pm)?"
                  r"|(上午|早上|中午|下午|傍晚|晚上)([一二三四五六七八九十]{1,2})[時點](半)?", re.I)
SLOT = re.compile(r"(上午|早上|中午|下午|傍晚|晚上)(?!\d|[一二三四五六七八九十]{1,2}[時點])")
TRAYS = re.compile(r"(?<![\d.])([-+±]?\d+(?:\.\d+)?)個?(?:穴)?盤")
PLANTS = re.compile(r"(?<![\d.])([-+±]?\d+(?:\.\d+)?)株")
CROP = re.compile(r"(甘藍|高麗菜)|(花椰菜)")
FIRST = r"這次|本次|此次|這批|首批|第一次|第一批|先送|先出|先到|先行|當天|當日"
LATER = (r"補送|補齊|補上|其餘|剩餘|剩下|餘下|其他|不足|短缺|尚缺|尚餘|還差|第二次|第二批|下一批|下批|另外|另有|後續|"
         r"未到|未能|再送|陸續|另行")
ALSO = r"另外|另有"          # one more thing: of this delivery or of the next one
NOT_NOW = r"來不及|無法|沒辦法|沒能|未能|不能|不夠"
SENT = r"送|到貨|交貨|出貨|收貨|抵達"
REPLY = r"回覆|確認|告知|通知我們|回電|回信|回報|聯絡"
CANCEL = r"取消|停送|作罷|暫停|不(?:再|會|用|必|能|可能)?(?:補送|送貨|送達|送到|出貨|到貨)"


def tidy(prose):
    """One line per paragraph, full-width forms folded, no blanks, 11,776 as 11776."""
    text = unicodedata.normalize("NFKC", prose)
    text = "\n".join(re.sub(r"\s+", "", p) for p in re.split(r"\n\s*\n", text))
    return re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)


def real_date(year, month, day):
    year = int(year or 2026)
    try:
        return date(year + 1911 if year < 1000 else year, int(month), int(day))        # 115 is 2026
    except ValueError:
        return None


def spans(text, pattern):
    """(start, end) of the pieces between separators."""
    at, found = 0, []
    for hit in re.finditer(pattern, text):
        found.append((at, hit.start()))
        at = hit.end()
    return found + [(at, len(text))]


class Notice:
    """`says` holds the facts the notice states, `wrong` the parts it contradicts."""

    def __init__(self, prose, facts):
        self.prose, self.facts = prose, facts
        self.first, self.second, self.reply = (date.fromisoformat(facts[k]) for k in ("delivery_date", "second_date", "reply_by"))
        self.says, self.wrong, self.dates, self.crop = set(), set(), 0, None
        self.shipment = "first"
        for a, z in spans(tidy(prose), r"[。;!?\n]"):
            self.sentence(tidy(prose)[a:z])
        if self.dates < 2:
            self.says.clear()

    def sentence(self, text):
        dates = [(m, real_date(m[2], m[3], m[4])) for m in DATE.finditer(text)]
        self.dates += len(dates)
        gone = re.search(CANCEL, text)
        if gone and not re.search(r"若|如果|如需|如要|如有|是否|要不要|想", text[:gone.start()]):
            self.wrong.add("delivery")
        clauses = spans(text, r"[,、:()]")
        for i, (hit, day) in enumerate(dates):
            stop = dates[i + 1][0].start() if i + 1 < len(dates) else len(text)
            lead = next(text[a:hit.start()] for a, z in clauses if a <= hit.start() <= z)
            early = re.search(rf"{WEEKDAY}{SLOT.pattern}\($", text[:hit.start()])       # 星期五上午(12月11日)
            weekday, slot = (early[1], early[2]) if early else (hit[1] or hit[5] or hit[6], "")
            self.date(day, weekday, lead, slot + text[hit.end():stop], text)
        for hit in TIME.finditer(text):
            if not five_pm(hit):
                self.wrong.add("reply")
        for hit in PLANTS.finditer(text):
            f = self.facts
            each = [f["cabbage_trays"], f["cauliflower_trays"], f["second_cauliflower_trays"]]
            if hit[1] == str(f["total_plants"]):
                self.says.add("total")
            elif hit[1] not in {"1", "128"} | {str(n * 128) for n in each}:
                self.wrong.add("quantities")
        self.trays(text, clauses, dates)

    def date(self, day, weekday, lead, after, sentence):
        if day not in (self.first, self.second, self.reply):
            self.wrong.add("other")
            return
        name = {self.first: "delivery", self.second: "second", self.reply: "reply"}[day]
        if weekday and WEEK[day.weekday()] != weekday.replace("天", "日"):
            self.wrong.add(name)
        slot = SLOT.search(after)
        slot = slot and slot[1].replace("早上", "上午")
        follows = re.sub(rf"^[,)]*(?:{SLOT.pattern})?[,]?(?:會|將|再|另|可以|可|為|是)*", "", after)
        if name == "delivery":
            if slot and slot != self.facts["delivery_slot"] or re.match("補送|補齊|補上", follows) or re.search("補送|第二次", lead) \
                    or re.match(r"(?:以|之)?前(?:請)?(?:回覆|確認)", follows):
                self.wrong.add(name)
            if slot and re.search(f"{SENT}|{FIRST}", sentence):
                self.says.add("delivery")
            if weekday:
                self.says.add("weekday")
        elif name == "second":
            if slot not in (None, "上午") or re.match(r"(?:以|之)?前(?:請)?(?:回覆|確認)", follows) or re.search("第一次|這次|本次", lead):
                self.wrong.add(name)
            if re.search(LATER, sentence) or self.shipment == "second":
                self.says.add("second_date")
        else:
            if re.match("送達|送貨|送到|到貨|補送", follows):
                self.wrong.add(name)
            if any(map(five_pm, TIME.finditer(after))) and "前" in after and re.search(REPLY, sentence):
                self.says.add("reply")

    def trays(self, text, clauses, dates):
        cues = [(m.start(), "first") for m in re.finditer(FIRST, text)] + [(m.start(), "second") for m in re.finditer(LATER, text)
                                                                                 if not re.match(ALSO, m[0])]
        cues += [(m.start(), "first" if d == self.first else "second") for m, d in dates if d in (self.first, self.second)]
        cues.sort()
        crops = [(m.start(), m.end(), "cabbage" if m[1] else "cauliflower") for m in CROP.finditer(text)]
        numbers, used = list(TRAYS.finditer(text)), set()
        inside = lambda at: next(i for i, (a, z) in enumerate(clauses) if a <= at <= z)  # noqa: E731
        for i, hit in enumerate(numbers):
            start, end = hit.span()
            mine = inside(start)
            a, z = clauses[mine]
            own = [c for c in cues if a <= c[0] < z]
            before = [c for c in cues if c[0] < start]
            later = clauses[mine + 1] if mine + 1 < len(clauses) else (0, 0)
            ahead = [c for c in cues if later[0] <= c[0] < later[1]] if not any(later[0] <= n.start() < later[1] for n in numbers) else []
            near = ([c for c in own if c[0] < start][-1:] or own[:1] or before[-1:] or ahead[:1])
            shipment = near[0][1] if near else self.shipment
            previous = numbers[i - 1].end() if i else 0
            following = numbers[i + 1].start() if i + 1 < len(numbers) else len(text)
            also, part = re.search(ALSO, text[previous:start]), i and re.search("其中", text[previous:start])
            if also:
                told = [c for c in own if previous + also.start() < c[0] < following and (c[0] < start or following >= z)
                        and not (c[1] == "first" and re.search(NOT_NOW, text[c[0]:z]))] or ahead \
                    or [c for c in own if c[0] < start and any(c[0] == m.start() for m, _ in dates)][-1:]
                shipment = told[0][1] if told else None
            touching = [c for c in crops if previous <= c[0] and c[0] not in used and c[1] <= start
                        and not re.search("[,、:()和與及跟]", text[c[1]:start])]
            behind = re.match(r"的?(?:(甘藍|高麗菜)|(花椰菜))", text[end:])
            run = [c[2] for c in crops if c[1] <= start]
            if re.search(r"共計?|合計|總計", text[max(a, start - 4):start]) and int(float(hit[1])) in self.totals():
                continue
            if re.search("各$", text[a:start]) and len(run) > 1:
                named = run[-2:]
            elif re.search("分別|依序|各為", text[:start]) and len(run) >= 2 and len([n for n in numbers if n.start() > crops[len(run) - 1][1]]) >= 2:
                named = [run[-2:][min(1, sum(n.start() > crops[len(run) - 1][1] and n.start() < start for n in numbers))]]
            elif touching:
                named = [touching[-1][2]]
            elif behind:
                named = ["cabbage" if behind[1] else "cauliflower"]
                used.add(end + behind.start(behind.lastindex))
            else:
                named = [run[-1] if run else self.crop]
            if "其中" in text[end:following]:
                if self.is_whole(hit[1], named[0], touching or behind):
                    continue
                if not named[0]:
                    self.wrong.add("quantities")
            if also:
                if not shipment:        # nothing says which delivery: the one that the number fits
                    fits = [s for s in ("first", "second") if hit[1] == str(self.right().get((named[0], s)))]
                    shipment = (fits or [before[-1][1] if before else "second"])[0]
                cues.append((start, shipment))
                cues.sort()
            whole = numbers[i - 1][1] if part and not touching and not behind else None
            for crop in named:
                self.amount(crop, shipment if crop != "cabbage" or own else "first", hit[1], text, whole)
        if crops:
            self.crop = crops[-1][2]
        if cues:
            self.shipment = cues[-1][1]

    def totals(self):
        f = self.facts
        now = f["cabbage_trays"] + f["cauliflower_trays"]
        return now, now + f["second_cauliflower_trays"]

    def is_whole(self, shown, crop, crop_named):
        """A sum that the notice then takes apart with 其中."""
        f = self.facts
        if crop_named:
            return crop == "cauliflower" and shown == str(f["cauliflower_trays"] + f["second_cauliflower_trays"])
        return shown in map(str, self.totals())

    def right(self):
        f = self.facts
        return {("cabbage", "first"): f["cabbage_trays"], ("cauliflower", "first"): f["cauliflower_trays"],
                ("cauliflower", "second"): f["second_cauliflower_trays"]}

    def amount(self, crop, shipment, shown, sentence, whole=None):
        """Check one number of trays. whole: the number it is said to be a part of (70盤,其中10盤)."""
        swap = self.facts["cabbage_trays"] - 60                   # 60 and 45 trays were ordered
        if whole and swap and shown == str(swap):                 # the swapped trays are cabbage now, and were cauliflower
            if shipment != "first" or whole != {"cabbage": str(self.facts["cabbage_trays"]), "cauliflower": "45"}.get(crop):
                self.wrong.add("quantities")
        elif shown == str(self.right().get((crop, shipment))):
            self.says.add(f"{crop} {shipment}")
        elif re.search("訂|原", sentence) and shown == {"cabbage": "60", "cauliflower": "45"}.get(crop):
            pass
        elif swap and shown == str(swap) and re.search("代替|替代|取代|補足|改用|改以|改送", sentence):
            pass
        elif crop:
            self.wrong.add("second" if shipment == "second" else "quantities")

    def broken_rules(self):
        """How many hard writing rules the notice breaks."""
        prose = self.prose
        paragraphs = [p for p in re.split(r"\n\s*\n", prose.strip()) if p.strip()]
        size, flat = len(re.sub(r"\s+", "", prose)), tidy(prose)
        kept = (
            len(paragraphs) == 3, 120 <= size <= 260, "貴場" in prose and not re.search("[您你]", prose),
            prose.count("抱歉") == 1, not re.search(r"[!！]|^\s*(?:[-*•‧]|\d+[.、)])", prose, re.M),
            not re.search(INTERNAL, flat), not (SIMPLIFIED.intersection(prose) or re.search(MAINLAND, flat)),
            not re.search(r"[一二三四五六七八九十百]盤|[一二三四五六七八九十]月[一二三四五六七八九十]", flat),
            not re.search(r"(.)\1{4,}", flat),
        )
        return kept.count(False)


def five_pm(hit):
    if hit[7]:
        return hit[6] in ("下午", "傍晚") and hit[7] == "五" and not hit[8]
    hour = int(hit[2]) + (12 if hit[5] and int(hit[2]) < 12 else 0)
    evening = hit[1] in ("下午", "傍晚")
    return (hour == 17 and hit[1] in (None, "下午", "傍晚") or hour == 5 and evening) and hit[3] in (None, "00") and not hit[4]
