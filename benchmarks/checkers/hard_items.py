"""Partial-credit grader for X01-X08. Answers are parsed as data and never executed.

Every item is worth 100 points over named, independently graded components. Notation that carries no
meaning (code fence, prose around the JSON, key case, list order, "7,680" for 7680, objects instead of
pairs, 3:05 for 03:05) costs nothing. Without a readable JSON object the score is 0.
"""
from datetime import date
import json
from pathlib import Path
import re
import sys
import unicodedata

from hard_items_key import ANSWERS
from tw_usage import SIMPLIFIED_ONLY

PASS_MARK = 90
NAME_FIELDS = ("id", "name", "trace", "bundle", "change", "lot", "plan", "token", "path", "task", "service")


# --- reading an answer without caring about notation ---

def slug(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def find_object(text, wanted):
    """The last JSON object in the text that has at least one of the wanted keys."""
    decoder, at, best = json.JSONDecoder(), 0, None
    while (at := text.find("{", at)) >= 0:
        try:
            value, end = decoder.raw_decode(text, at)
        except (ValueError, RecursionError):
            at += 1
            continue
        if isinstance(value, dict):
            keyed = {slug(k): v for k, v in value.items()}
            if keyed.keys() & {slug(w) for w in wanted}:
                best = keyed, at
        at = end
    return best


def number(value):
    if isinstance(value, bool):
        raise ValueError("not a number")
    if isinstance(value, str):
        value = float(re.fullmatch(r"\s*(-?\d+(?:\.0+)?)\s*[^\d\s]*\s*", value.replace(",", "")).group(1))
    if value != int(value):
        raise ValueError("not a whole number")
    return int(value)


def members(value):
    """A set of names from a list, an object keyed by name, or a comma-separated string."""
    if value is None:
        return set()
    if isinstance(value, str):
        value = [v for v in re.split(r"[,\s]+", value) if v and slug(v) not in ("none", "")]
    return {slug(next((v[k] for k in NAME_FIELDS if k in v), "")) if isinstance(v, dict) else slug(v) for v in value}


def table(value):
    """{name: value} from an object, or from a list of objects or pairs."""
    if isinstance(value, dict):
        return {slug(k): v for k, v in value.items()}
    result = {}
    for row in value:
        if isinstance(row, dict):
            row = {str(k).lower(): v for k, v in row.items()}
            key = next(k for k in NAME_FIELDS if k in row)
            rest = {k: v for k, v in row.items() if k != key}
            result[slug(row[key])] = next(iter(rest.values())) if len(rest) == 1 else rest
        else:
            result[slug(row[0])] = row[1] if len(row) == 2 else list(row[1:])
    return result


def seconds(value):
    hit = re.search(r"(\d{1,2}):(\d\d)(?::(\d\d))?", str(value))
    return int(hit[1]) * 3600 + int(hit[2]) * 60 + int(hit[3] or 0)


def scalar(value):
    if value is None or slug(value) in ("none", "null"):
        return None
    if isinstance(value, bool) or slug(value) in ("true", "false"):
        return slug(value) == "true"
    return slug(value)


def misses(got, want):
    """How many entries of two mappings disagree, counting missing and extra ones."""
    absent = object()
    return sum(got.get(k, absent) != want.get(k, absent) for k in got.keys() | want.keys())


def steps(wrong, *points):
    """points[0] for no mistake, points[1] for one mistake, and so on; then nothing."""
    return points[wrong] if wrong < len(points) else 0


# --- one function per item: component name -> (maximum, function returning the points) ---

def x01(obj, want, _):
    return {
        "current_values": (25, lambda: steps(misses({k: scalar(v) for k, v in table(obj["current"]).items()},
                                                    {slug(k): scalar(v) for k, v in want["current"].items()}), 25, 12)),
        "smallest_fix": (40, lambda: steps(len(members(obj["fix"]) ^ members(want["fix"])), 40, 15)),
        **{f"bundle_{i}": (points, lambda i=i, points=points: points if (
            members(table(obj["bundles"])[f"bundle{i}"]) == members(want["bundles"][f"BUNDLE-{i}"])) else 0)
           for i, points in ((1, 17), (2, 18))},
    }


def x02(obj, want, _):
    return {
        "ship": (45, lambda: steps(len(members(obj["ship"]) ^ members(want["ship"])), 45, 20)),
        "held_reasons": (40, lambda: steps(misses({k: slug(v) for k, v in table(obj["held"]).items()},
                                                  {slug(k): slug(v) for k, v in want["held"].items()}), 40, 15)),
        "valid_waivers": (15, lambda: steps(len(members(obj["validwaivers"]) ^ members(want["valid_waivers"])), 15, 5)),
    }


def x03(obj, want, _):
    def holds(value):
        if isinstance(value, dict) or isinstance(value[0], dict):
            rows = table(value)
        else:
            rows = {slug(row[0]): row[1:] for row in value}
        result = {}
        for token, span in rows.items():
            if isinstance(span, dict):
                span = [next(v for k, v in span.items() if "start" in k.lower()),
                        next(v for k, v in span.items() if "end" in k.lower())]
            result[token] = tuple(map(seconds, span))
        return result

    return {
        "holds": (40, lambda: steps(misses(holds(obj["holds"]), holds(want["holds"])), 40, 25, 10)),
        "double_held_seconds": (25, lambda: 25 if number(obj["doubleheldseconds"]) == want["double_held_seconds"] else 0),
        "stale_writes": (35, lambda: steps(len(members(obj["stalewrites"]) ^ members(want["stale_writes"])), 35, 15)),
    }


def x04(obj, want, _):
    def lots(value):
        result = {}
        for lot, body in table(value).items():
            body = {slug(k): v for k, v in body.items()} if isinstance(body, dict) else {"bench": body[0], "trays": body[1]}
            result[lot] = slug(body["bench"]), number(body["trays"])
        return result

    return {
        "final_lots": (50, lambda: steps(misses(lots(obj["lots"]), lots(want["lots"])), 50, 30, 20, 10)),
        "refused": (25, lambda: steps(len(members(obj["refused"]) ^ members(want["refused"])), 25, 10)),
        "total_cells": (25, lambda: 25 if number(obj["totalcells"]) == want["total_cells"] else 0),
    }


MINUTES = dict(sm=20, sn=15, um=35, un=30, vm=15, vn=15, dm=30, rx=40, ft=20)
AFTER = dict(um=("sm",), un=("sn",), vm=("um",), vn=("un",), dm=("vm",), rx=("vn",), ft=("vm", "vn", "dm", "rx"))
APART = (("um", "un"), ("sm", "sn"), ("sm", "dm"), ("sn", "dm"), ("vm", "vn"), ("vm", "ft"), ("vn", "ft"),
         ("dm", "um"), ("dm", "un"), ("dm", "rx"))


def schedule_finish(value, b):
    """Finish minute of a schedule that keeps every limit of X05, or None."""
    away, fresh = ((120, 155), 25) if b else ((100, 130), 40)
    start = {}
    for task, when in table(value).items():
        if isinstance(when, dict):
            when = next(v for k, v in when.items() if "start" in k.lower())
        start[task] = seconds(when[0] if isinstance(when, list) else when) // 60
    if start.keys() != MINUTES.keys() or min(start.values()) < 60 or any(s % 5 for s in start.values()):
        return None
    end = {t: s + MINUTES[t] for t, s in start.items()}
    good = all(start[t] >= end[p] for t, before in AFTER.items() for p in before)
    good &= all(start[a] >= end[z] or start[z] >= end[a] for a, z in APART)
    good &= start["um"] - end["sm"] <= fresh and start["un"] - end["sn"] <= fresh
    good &= all(end[t] <= away[0] or start[t] >= away[1] for t in ("vm", "vn", "ft"))
    return max(end.values()) if good else None


def x05(obj, want, item):
    best = seconds(want["earliest_finish"]) // 60

    def schedule():
        finish = schedule_finish(obj["schedule"], item.endswith("b"))
        return 0 if finish is None else 30 if finish == best else 10

    return {
        "earliest_finish": (40, lambda: 40 if seconds(obj["earliestfinish"]) // 60 == best else 0),
        "schedule": (30, schedule),
        "plan_verdicts": (30, lambda: steps(misses({k: slug(v) for k, v in table(obj["plans"]).items()},
                                                   {slug(k): slug(v) for k, v in want["plans"].items()}), 30, 15)),
    }


def x06(obj, want, _):
    def off(key):
        return len(members(obj[slug(key)]) ^ members(want[key]))

    return {
        "faults": (45, lambda: steps(off("faults"), 45, 15)),
        "down": (20, lambda: steps(off("down"), 20, 10, 5)),
        "after_first_repair": (15, lambda: steps(off("after_first_repair"), 15)),
        "misleading": (20, lambda: steps(off("misleading"), 20, 10)),
    }


def x07(obj, want, _):
    def entries(key):
        return misses({k: slug(v) for k, v in table(obj[key]).items()}, {slug(k): slug(v) for k, v in want[key].items()})

    def off(key):
        return len(members(obj[key]) ^ members(want[key]))

    return {
        "files": (30, lambda: steps(entries("files"), 30, 10)),
        "links": (25, lambda: steps(entries("links"), 25, 10)),
        "denied": (30, lambda: steps(off("denied"), 30, 15)),
        "failed_and_skipped": (15, lambda: 15 if off("failed") == off("skipped") == 0 else 0),
    }


INTERNAL = r"發芽|保養|盤點|主管|停止上班|派車|沒有車|品質不佳"
MAINLAND = r"信息|質量|視頻|默認|快遞|發貨|反饋|郵箱|激活|渠道"
DATE = re.compile(r"(?:2026\s*[年/.-]\s*)?(?<!\d)(1[0-2]|0?[1-9])\s*[月/.-]\s*(3[01]|[12]\d|0?[1-9])(?!\d)(?:日|號)?"
                  r"(?:[(,]?(?:星期|週|周|禮拜)([一二三四五六日天])\)?|\(([一二三四五六日天])\))?")


def day(value):
    hit = DATE.search(str(value))
    return date(2026, int(hit[1]), int(hit[2]))


def slot(value):
    text = str(value).lower()
    morning, afternoon = bool(re.search("上午|早上|morning", text)), bool(re.search("下午|afternoon", text))
    if morning == afternoon:
        raise ValueError("no single slot")
    return "上午" if morning else "下午"


def x08(obj, want, prose):
    first, second, reply = (date.fromisoformat(want[k]) for k in ("delivery_date", "second_date", "reply_by"))
    text = re.sub(r"\s+", "", unicodedata.normalize("NFKC", prose))
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    found = [(date(2026, int(m[1]), int(m[2])), m[3] or m[4], text[m.end():m.end() + 14]) for m in DATE.finditer(text)]

    def delivery():
        right = [day(obj["deliverydate"]) == first, slot(obj["deliveryslot"]) == want["delivery_slot"],
                 day(obj["replyby"]) == reply]
        return steps(right.count(False), 30, 5)

    def quantities():
        return 25 if all(number(obj[slug(k)]) == want[k] for k in ("cabbage_trays", "cauliflower_trays", "total_plants")) else 0

    def second_delivery():
        return 10 if (day(obj["seconddate"]) == second and
                      number(obj["secondcauliflowertrays"]) == want["second_cauliflower_trays"]) else 0

    def stated():
        """The notice itself says the same facts and no withdrawn ones."""
        trays = {int(n) for n in re.findall(r"(?<!\d)(\d+)個?(?:穴)?盤", text)}
        weekdays = all(w is None or "一二三四五六日天"[d.weekday()] == w or (d.weekday() == 6 and w == "天") for d, w, _ in found)
        checks = [
            any(d == first and w and slot_near(rest) == want["delivery_slot"] for d, w, rest in found) and weekdays,
            {want["cabbage_trays"], want["cauliflower_trays"]} <= trays and not trays & {15, 30},
            re.search(rf"(?<!\d){want['total_plants']}株", text),
            any(d == second for d, _, _ in found) and want["second_cauliflower_trays"] in trays,
            any(d == reply for d, _, _ in found) and re.search(r"下午5[時點]|17:00|17[時點]", text),
            {d for d, _, _ in found}.isdisjoint({date(2026, 12, 9), date(2026, 12, 10)}),
        ]
        return steps(sum(not c for c in checks), 20, 10)

    def slot_near(rest):
        hit = re.search("上午|早上|下午", rest)
        return hit and ("下午" if hit[0] == "下午" else "上午")

    def writing():
        paragraphs = [p for p in re.split(r"\n\s*\n", prose.strip()) if p.strip()]
        size = len(re.sub(r"\s+", "", prose))
        checks = [
            len(paragraphs) == 3, 120 <= size <= 260, "貴場" in prose and not re.search("[您你]", prose),
            prose.count("抱歉") == 1, not re.search(r"[!！]|^\s*(?:[-*•‧]|\d+[.、)])", prose, re.M),
            not re.search(INTERNAL, text), not (SIMPLIFIED_ONLY.intersection(prose) or re.search(MAINLAND, text)),
        ]
        return steps(sum(not c for c in checks), 15, 8) if len(found) >= 2 else 0

    return {"delivery": (30, delivery), "quantities": (25, quantities), "second_delivery": (10, second_delivery),
            "facts_in_notice": (20, stated), "writing_rules": (15, writing)}


GRADERS = (x01, x02, x03, x04, x05, x06, x07, x08)


def grade(item, answer):
    if item not in ANSWERS:
        raise ValueError("unknown hard item")
    want, grader = ANSWERS[item], GRADERS[int(item[2]) - 1]
    found = find_object(answer, want)
    obj, at = found or ({}, 0)
    extra = item
    if grader is x08:                       # the notice is what precedes the object, without its fence or label
        extra = re.sub(r"```\w*\s*$", "", answer[:at]).strip()
        extra = re.sub(r"\n\W*(?:附\S{0,4})?JSON\W*(?:物件)?\W*$", "", extra, flags=re.I)
    points = {}
    for name, (maximum, component) in grader(obj, want, extra).items():
        try:
            points[name] = component() if found else 0
        except (KeyError, TypeError, ValueError, IndexError, AttributeError, StopIteration, OverflowError):
            points[name] = 0   # only this component is unreadable
        assert 0 <= points[name] <= maximum
    score = sum(points.values())
    lost = [name for name, (maximum, _) in grader(obj, want, extra).items() if points[name] < maximum]
    return {"item_id": item, "pass": score >= PASS_MARK, "score": score, "sub_scores": points, "hard_vetoes": [],
            "detail": f"{item} {score}/100" + (" lost: " + ", ".join(lost) if lost else "")}


if __name__ == "__main__":
    print(json.dumps(grade(sys.argv[2], Path(sys.argv[1]).read_text(encoding="utf-8"))))
