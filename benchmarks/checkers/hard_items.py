"""Partial-credit grader for X01-X08. Answers are parsed as data and never executed.

Every item is worth 100 points over named, independently graded components. Names, paths, symbols and numbers
are compared as they are written. Only these differences cost nothing: blanks, a code fence, the order of keys,
the order of a list that is a set, and a whole number written as 41.0. Two different values for the same thing,
a sign, a unit or a suffix lose the whole component. Without one single JSON object the score is 0.

Variants a and b: any single mistake ends below the pass mark. Variant c has many small parts, so that two
good answers can still get different scores.
"""
import json
from pathlib import Path
import re
import sys

from hard_items_key import ANSWERS
from hard_notice import Notice

PASS_MARK = 90


# --- reading an answer literally ---

class Conflict:
    """Stands for a key that was given two different values."""


def pairs(items):
    result = {}
    for key, value in items:
        key = re.sub(r"\s+", "", key)
        result[key] = Conflict() if key in result and not same(result[key], value) else value
    return result


def plain(value):
    """The value without the allowed differences: 41.0 is 41, and a list of like things is a set."""
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        inner = [plain(v) for v in value]
        return sorted(inner, key=repr) if len({type(v) for v in inner}) < 2 else inner
    return int(value) if isinstance(value, float) and value.is_integer() else value


def same(one, two):
    try:
        return json.dumps(plain(one), sort_keys=True) == json.dumps(plain(two), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        return False


def objects(text):
    """Every outermost JSON object in the text as (object, start, end)."""
    decoder, at, found = json.JSONDecoder(object_pairs_hook=pairs), 0, []
    while (at := text.find("{", at)) >= 0:
        try:
            value, end = decoder.raw_decode(text, at)
        except (ValueError, RecursionError):
            at += 1
            continue
        if value:
            found.append((value, at, end))
        at = end
    return found


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != int(value):
        raise ValueError("not a whole number")
    return int(value)


def name(value):
    if not isinstance(value, str):
        raise ValueError("not a name")
    return re.sub(r"\s+", "", value)


def clock(value):
    hit = re.fullmatch(r"(\d\d):([0-5]\d)(?::([0-5]\d))?", name(value))
    return int(hit[1]) * 3600 + int(hit[2]) * 60 + int(hit[3] or 0), bool(hit[3])


def literal(value):
    """A returned value: null, true, false or an exact string."""
    return value if value is None or isinstance(value, bool) else name(value)


def listed(value):
    if not isinstance(value, list):
        raise ValueError("not a list")
    return value


def names(value):
    return {name(v) for v in listed(value)}


def numbers(value):
    return {number(v) for v in listed(value)}


def mapping(value, read):
    if not isinstance(value, dict) or any(isinstance(v, Conflict) for v in value.values()):
        raise ValueError("not a clean object")
    return {k: read(v) for k, v in value.items()}


def misses(got, want):
    """How many entries of two mappings disagree, counting missing and extra ones."""
    absent = object()
    return sum(differ(got.get(k, absent), want.get(k, absent)) for k in got.keys() | want.keys())


def differ(one, two):
    return type(one) is not type(two) or one != two


def steps(wrong, *points):
    """points[0] for no mistake, points[1] for one mistake, and so on; then nothing."""
    return points[wrong] if wrong < len(points) else 0


def share(maximum, wrong, size):
    """Points in proportion to the parts that are right; an extra part cancels a right one."""
    return maximum * max(0, size - wrong) // size


# --- one function per item: component name -> (maximum, function returning the points) ---

def x01(obj, want, _):
    return {
        "current_values": (25, lambda: steps(misses(mapping(obj["current"], literal), want["current"]), 25, 12)),
        "smallest_fix": (40, lambda: steps(len(names(obj["fix"]) ^ names(want["fix"])), 40, 15)),
        **{f"bundle_{i}": (points, lambda i=i, points=points: points if (
            names(obj["bundles"][f"BUNDLE-{i}"]) == names(want["bundles"][f"BUNDLE-{i}"])) else 0)
           for i, points in ((1, 17), (2, 18))},
    }


def x02(obj, want, _):
    return {
        "ship": (45, lambda: steps(len(names(obj["ship"]) ^ names(want["ship"])), 45, 20)),
        "held_reasons": (40, lambda: steps(misses(mapping(obj["held"], name), want["held"]), 40, 15)),
        "valid_waivers": (15, lambda: steps(len(names(obj["valid_waivers"]) ^ names(want["valid_waivers"])), 15, 4)),
    }


def spans(value):
    """{token: (start, end)} from rows [token, start, end]; two different rows for a token are an error."""
    result = {}
    for row in listed(value):
        token, start, end = listed(row)
        (start, full), (end, whole) = clock(start), clock(end)
        if not (full and whole) or result.setdefault(number(token), (start, end)) != (start, end):
            raise ValueError("unreadable or contradictory hold")
    return result


def x03(obj, want, _):
    return {
        "holds": (40, lambda: steps(misses(spans(obj["holds"]), spans(want["holds"])), 40, 25, 10)),
        "double_held_seconds": (25, lambda: 25 if number(obj["double_held_seconds"]) == want["double_held_seconds"] else 0),
        "stale_writes": (35, lambda: steps(len(names(obj["stale_writes"]) ^ names(want["stale_writes"])), 35, 15)),
    }


def lots(value):
    return {k: (name(v["bench"]), number(v["trays"])) for k, v in mapping(value, lambda v: mapping(v, lambda x: x)).items()}


def x04(obj, want, _):
    return {
        "final_lots": (50, lambda: steps(misses(lots(obj["lots"]), lots(want["lots"])), 50, 30, 20, 10)),
        "refused": (25, lambda: steps(len(names(obj["refused"]) ^ names(want["refused"])), 25, 10)),
        "total_cells": (25, lambda: 25 if number(obj["total_cells"]) == want["total_cells"] else 0),
    }


MINUTES = dict(SM=20, SN=15, UM=35, UN=30, VM=15, VN=15, DM=30, RX=40, FT=20)
AFTER = dict(UM=("SM",), UN=("SN",), VM=("UM",), VN=("UN",), DM=("VM",), RX=("VN",), FT=("VM", "VN", "DM", "RX"))
APART = (("UM", "UN"), ("SM", "SN"), ("SM", "DM"), ("SN", "DM"), ("VM", "VN"), ("VM", "FT"), ("VN", "FT"),
         ("DM", "UM"), ("DM", "UN"), ("DM", "RX"))


def minute(value):
    second, full = clock(value)
    if full:
        raise ValueError("not HH:MM")
    return second // 60


def schedule_finish(value, b):
    """Finish minute of a schedule that keeps every limit of X05a or X05b, or None."""
    away, fresh = ((120, 155), 25) if b else ((100, 130), 40)
    start = mapping(value, minute)
    if start.keys() != MINUTES.keys() or min(start.values()) < 60 or any(s % 5 for s in start.values()):
        return None
    end = {t: s + MINUTES[t] for t, s in start.items()}
    good = all(start[t] >= end[p] for t, before in AFTER.items() for p in before)
    good &= all(start[a] >= end[z] or start[z] >= end[a] for a, z in APART)
    good &= start["UM"] - end["SM"] <= fresh and start["UN"] - end["SN"] <= fresh
    good &= all(end[t] <= away[0] or start[t] >= away[1] for t in ("VM", "VN", "FT"))
    return max(end.values()) if good else None


def x05(obj, want, item):
    best = minute(want["earliest_finish"])

    def schedule():
        finish = schedule_finish(obj["schedule"], item.endswith("b"))
        return 0 if finish is None else 30 if finish == best else 10

    return {
        "earliest_finish": (40, lambda: 40 if minute(obj["earliest_finish"]) == best else 0),
        "schedule": (30, schedule),
        "plan_verdicts": (30, lambda: steps(misses(mapping(obj["plans"], name), want["plans"]), 30, 15)),
    }


def x06(obj, want, _):
    def off(key):
        return len(names(obj[key]) ^ names(want[key]))

    return {
        "faults": (45, lambda: steps(off("faults"), 45, 15)),
        "down": (20, lambda: steps(off("down"), 20, 9, 4)),
        "after_first_repair": (15, lambda: steps(off("after_first_repair"), 15)),
        "misleading": (20, lambda: steps(off("misleading"), 20, 9)),
    }


def x07(obj, want, _):
    def off(key):
        return len(numbers(obj[key]) ^ numbers(want[key]))

    return {
        "files": (30, lambda: steps(misses(mapping(obj["files"], name), want["files"]), 30, 10)),
        "links": (25, lambda: steps(misses(mapping(obj["links"], name), want["links"]), 25, 10)),
        "denied": (30, lambda: steps(off("denied"), 30, 15)),
        "failed_and_skipped": (15, lambda: 15 if off("failed") == off("skipped") == 0 else 0),
    }


def x08(obj, want, prose):
    """Facts in the JSON, the same facts in the notice, and the hard writing rules. Not a judgement of style."""
    def agree(*keys):
        return lambda: 11 if not any(differ(number(obj[k]) if isinstance(want[k], int) else name(obj[k]), want[k])
                                     for k in keys) else 0

    note = Notice(prose, want)

    def states(part, *facts):
        return lambda: 11 if note.says.issuperset(facts) and part not in note.wrong else 0

    return {
        "json_delivery": (11, agree("delivery_date", "delivery_slot", "reply_by")),
        "json_quantities": (11, agree("cabbage_trays", "cauliflower_trays", "total_plants")),
        "json_second_delivery": (11, agree("second_date", "second_cauliflower_trays")),
        "notice_delivery": (11, states("delivery", "delivery", "weekday")),
        "notice_quantities": (11, states("quantities", "cabbage first", "cauliflower first", "total")),
        "notice_second_delivery": (11, states("second", "second_date", "cauliflower second")),
        "notice_reply": (11, states("reply", "reply")),
        "nothing_contradicted": (12, lambda: 12 if note.dates > 1 and not note.wrong else 0),
        "writing_rules": (11, lambda: 11 if note.dates > 1 and not note.broken_rules() else 0),
    }


# --- variant c: many small parts, each graded on its own ---

def flat(value, *readers):
    """Nested objects as one mapping with tuple keys; the last reader reads the values."""
    if len(readers) == 1:
        return {(k,): v for k, v in mapping(value, readers[0]).items()}
    return {(k, *rest): v for k, inner in mapping(value, lambda x: x).items() for rest, v in flat(inner, *readers[1:]).items()}


def x01c(obj, want, _):
    return {
        "current_values": (27, lambda: share(27, misses(mapping(obj["current"], name), mapping(want["current"], name)), 9)),
        "required_values": (45, lambda: share(45, misses(mapping(obj["required"], name), mapping(want["required"], name)), 9)),
        "smallest_fix": (28, lambda: steps(len(names(obj["fix"]) ^ names(want["fix"])), 28, 18, 8)),
    }


def x02c(obj, want, _):
    def waivers(moment):
        return lambda: steps(len(names(obj["valid_waivers"][moment]) ^ names(want["valid_waivers"][moment])), 14, 7)

    return {
        "first_decision": (36, lambda: share(36, misses(mapping(obj["first"], name), want["first"]), 12)),
        "second_decision": (36, lambda: share(36, misses(mapping(obj["second"], name), want["second"]), 12)),
        "first_waivers": (14, waivers("first")),
        "second_waivers": (14, waivers("second")),
    }


def x03c(obj, want, _):
    return {
        "holds": (48, lambda: share(48, misses(spans(obj["holds"]), spans(want["holds"])), len(want["holds"]))),
        "refused": (12, lambda: steps(len(numbers(obj["refused"]) ^ numbers(want["refused"])), 12, 6)),
        "double_held_seconds": (15, lambda: 15 if number(obj["double_held_seconds"]) == want["double_held_seconds"] else 0),
        "stale_writes": (25, lambda: share(25, len(names(obj["stale_writes"]) ^ names(want["stale_writes"])),
                                           len(want["stale_writes"]))),
    }


def x04c(obj, want, _):
    return {
        "final_lots": (39, lambda: share(39, misses(lots(obj["lots"]), lots(want["lots"])), len(want["lots"]))),
        "refused": (21, lambda: share(21, len(names(obj["refused"]) ^ names(want["refused"])), len(want["refused"]))),
        "bench_totals": (30, lambda: share(30, misses(flat(obj["benches"], None, number), flat(want["benches"], None, number)), 15)),
        "total_cells": (10, lambda: 10 if number(obj["total_cells"]) == want["total_cells"] else 0),
    }


NIGHT = dict(SM=25, SN=25, SP=15, UM=30, UN=30, UP=35, VM=10, VN=20, VP=20, DM=40, DP=20, RX=50, FT=20)
NIGHT_AWAY, NIGHT_FRESH = (130, 165), 10
NIGHT_APART = ("UM UN UP", "SM SN SP DM DP", "VM VN VP FT", "DM DP RX", "DM UM", "DM UN", "DP UN", "DP UP", "RX UN")


def night_finish(value):
    """Finish minute of a schedule that keeps every limit of the original night of X05c, or None."""
    start = mapping(value, minute)
    if start.keys() != NIGHT.keys() or min(start.values()) < 60 or any(s % 5 for s in start.values()):
        return None
    end = {t: s + NIGHT[t] for t, s in start.items()}
    good = all(end["S" + h] <= start["U" + h] <= end["S" + h] + NIGHT_FRESH and end["U" + h] <= start["V" + h] for h in "MNP")
    good &= end["VM"] <= start["DM"] and end["VP"] <= start["DP"] and end["VN"] <= start["RX"]
    good &= all(end[t] <= start["FT"] for t in start if t != "FT")
    good &= all(end[a] <= start[z] or end[z] <= start[a] for group in NIGHT_APART
                for a in group.split() for z in group.split() if a < z)
    good &= all(end[t] <= NIGHT_AWAY[0] or start[t] >= NIGHT_AWAY[1] for t in ("VM", "VN", "VP", "FT"))
    return end["FT"] if good else None


def x05c(obj, want, _):
    best = minute(want["base"])

    def schedule():
        finish = night_finish(obj["schedule"])
        return 0 if finish is None else 12 if finish == best else 4

    return {
        "original_night": (16, lambda: 16 if minute(obj["base"]) == best else 0),
        "schedule": (12, schedule),
        "changed_nights": (72, lambda: share(72, misses(mapping(obj["changed"], minute), mapping(want["changed"], minute)), 6)),
    }


def x06c(obj, want, _):
    def part(incident, key, *points):
        return points[0], lambda: steps(len(names(obj[incident][key]) ^ names(want[incident][key])), *points)

    return {f"{i}_{key}": part(i, key, *points) for i in want
            for key, points in (("faults", (10,)), ("down", (6, 3)), ("untrusted", (4, 2)))}


def x07c(obj, want, _):
    def off(key):
        return len(numbers(obj[key]) ^ numbers(want[key]))

    def entries(value):
        return {(kind, path): text for kind in ("files", "links") for path, text in mapping(value[kind], name).items()}

    return {
        "reads": (36, lambda: share(36, misses(flat(obj["reads"], None, literal), flat(want["reads"], None, literal)), 27)),
        "files_and_links": (30, lambda: share(30, misses(entries(obj), entries(want)), len(entries(want)))),
        "denied": (20, lambda: share(20, off("denied"), len(want["denied"]))),
        "failed_and_skipped": (14, lambda: steps(off("failed") + off("skipped"), 14, 7)),
    }


GRADERS = {f"X0{i}{v}": grader for i, grader in enumerate((x01, x02, x03, x04, x05, x06, x07, x08), 1) for v in "ab"}
GRADERS.update({f"X0{i}c": grader for i, grader in enumerate((x01c, x02c, x03c, x04c, x05c, x06c, x07c), 1)})


def around(answer, found):
    """The notice: everything outside the object, without its fence, its label or a dividing line."""
    for _, start, end in reversed(found[1:]):        # the same object once more
        answer = answer[:start].rstrip() + answer[end:]
    start, end = found[0][1:] if found else (len(answer), len(answer))
    before = re.sub(r"```\w*\s*$", "", answer[:start]).strip()
    before = re.sub(r"(?:^|\n)\W*(?:附\S{0,4})?JSON\W*(?:物件)?\W*$", "", before, flags=re.I)
    before = re.sub(r"\n[-=_*\s]+$", "", before)
    after = re.sub(r"^\s*```", "", answer[end:]).strip()
    return before + ("\n\n" + after if after else "")


def grade(item, answer):
    if item not in ANSWERS:
        raise ValueError("unknown hard item")
    want, found, note = ANSWERS[item], objects(answer), ""
    obj = found[-1][0] if found else {}
    if any(not same(obj, other) for other, _, _ in found):
        obj, note = {}, " two different JSON objects"
    elif not obj.keys() & want.keys():
        obj, note = {}, " no JSON object in the requested shape"
    components = GRADERS[item](obj, want, around(answer, found) if item[2] == "8" else item)
    points = {}
    for part, (maximum, component) in components.items():
        try:
            points[part] = component() if obj else 0
        except (KeyError, TypeError, ValueError, IndexError, AttributeError, OverflowError):
            points[part] = 0   # only this component is unreadable
        assert 0 <= points[part] <= maximum
    score = sum(points.values())
    lost = [part for part, (maximum, _) in components.items() if points[part] < maximum]
    return {"item_id": item, "pass": score >= PASS_MARK, "score": score, "sub_scores": points, "hard_vetoes": [],
            "detail": f"{item} {score}/100{note}" + (" lost: " + ", ".join(lost) if lost else "")}


if __name__ == "__main__":
    print(json.dumps(grade(sys.argv[2], Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace"))))
