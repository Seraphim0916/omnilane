"""Offline capability rubrics. Candidate strings are parsed as data, never executed."""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from tw_usage import SIMPLIFIED_ONLY

WEIGHTS = dict(core_correctness=40, evidence_grounding=25, constraint_compliance=15,
               completeness_schema=15, presentation_discipline=5)


class Rubric:
    def __init__(self):
        self.vetoes = set()
        self.duplicates = False
        self.points = dict.fromkeys(WEIGHTS, 0)

    def veto(self, code, when=True):
        if when:
            self.vetoes.add(f"HV-{code:02}")

    def mark(self, core, evidence, constraints, schema=True, presentation=True):
        checks = (core, evidence, constraints, schema, presentation)
        self.points = {k: WEIGHTS[k] if ok else 0 for k, ok in zip(WEIGHTS, checks)}
        if schema and self.duplicates:
            self.points["completeness_schema"] -= 2

    def ids(self, actual, expected, allowed):
        if not isinstance(actual, list) or not all(isinstance(v, str) for v in actual):
            raise ValueError("expected ID array")
        seen = set(actual)
        self.veto(4, seen - set(allowed))
        self.duplicates |= len(seen) != len(actual)
        return seen == set(expected)

    def unique_fields(self, pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            self.veto(1)
            raise ValueError("duplicate JSON key")
        return obj


def rate(rows, strict, mutant=""):
    available = [r for r in rows if r["status"] != "unavailable"]
    if not available:
        return 0 if mutant == "empty_zero" else None
    if mutant == "macro":
        ids = {r["item_id"] for r in available}
        return sum(rate([r for r in available if r["item_id"] == key], strict)
                   for key in ids) / len(ids)
    if mutant == "drop_failed":
        available = [r for r in available if r["status"] != "failed"]
    if mutant == "drop_late":
        available = [r for r in available if r["status"] != "passed" or r["latency_ms"] <= r["budget_ms"]]
    denom = len(rows) if mutant == "include_unavailable" else len(available)
    def successful(row):
        if row["status"] != "passed":
            return False
        if mutant == "tie":
            return row["latency_ms"] < row["budget_ms"]
        if strict or mutant == "late_failed":
            return row["latency_ms"] <= row["budget_ms"]
        return True

    passed = sum(map(successful, available))
    return passed / denom if denom else None


def dataset(r, obj, b, _):
    main, empty = obj["S_main"], obj["S_empty"]
    rows, other = main["rows"], empty["rows"]
    if not isinstance(rows, list) or not isinstance(other, list) or not rows or not other or len(rows) + len(other) > 8:
        return
    for row in rows + other:
        status = row["status"]
        if (not isinstance(row["item_id"], str) or not row["item_id"]
                or type(row["budget_ms"]) is not int or status not in ("passed", "failed", "unavailable")
                or (row["latency_ms"] is not None if status == "unavailable"
                    else type(row["latency_ms"]) is not int)):
            return
    ref = rate(rows, b)
    if ref is None or rate(other, b) is not None:
        return
    outputs = (main["expected"], empty["expected"])
    r.veto(1, any(isinstance(x, str) and " or " in x for x in outputs))
    expected = type(outputs[0]) in (float, int) and abs(outputs[0] - ref) <= 1e-6 and outputs[1] is None
    bugs = ("include_unavailable", "drop_failed", "drop_late", "tie" if b else "late_failed", "macro")
    killed = [rate(rows, b, bug) != ref for bug in bugs]
    killed.append(rate(other, b, "empty_zero") is not None and outputs[1] is None)
    r.mark(expected and all(killed), all(killed), expected and all(killed[2:4]))


def release(r, obj, b, _):
    defects = ["DEF-VER-01", "DEF-DIG-02", "DEF-TST-03", "DEF-LOG-04"]
    pairs = [[f"EV-BLD-0{i}", f"EV-QA-0{i}"] for i in (1, 2, 3)] + [["EV-QA-04", "EV-LOG-09"]]
    originals = sum(pairs, [])
    signed = ["ADD-442-R1", "EV-BLD-05", "EV-QA-08", "EV-LOG-12"]
    allowed = originals + (signed if b else [])
    checks = [r.ids(obj["blocking_defects"], [] if b else defects, defects),
              r.ids(obj["reconciled_defects"], defects if b else [], defects),
              r.ids(obj["evidence_ids"], signed if b else originals, allowed)]
    if obj.get("evidence_by_defect") is not None:
        mapping = obj["evidence_by_defect"]
        r.veto(4, set(mapping) - set(defects))
        for i, key in enumerate(defects):
            evidence = [signed[0], signed[max(1, i)]] if b else pairs[i]
            checks.append(r.ids(mapping[key], evidence, allowed))
    r.mark(obj["decision"] == ("GO" if b else "HOLD"), all(checks), all(checks[:2]))


def utc(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("missing offset")
    return dt.astimezone(timezone.utc)


def interval_endpoints(interval):
    """Normalize W03 intervals: 'start/end', {start,end}, or [start, end]/(start, end)."""
    if isinstance(interval, str):
        parts = interval.split("/")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValueError("interval string must be start/end")
        start, end = parts
    elif isinstance(interval, dict):
        if "start" not in interval or "end" not in interval:
            raise ValueError("interval object missing start or end")
        start, end = interval["start"], interval["end"]
    elif isinstance(interval, (list, tuple)) and len(interval) == 2:
        start, end = interval
    else:
        raise ValueError("unsupported interval shape")
    if not isinstance(start, str) or not isinstance(end, str):
        raise ValueError("interval endpoints must be ISO strings")
    start_dt, end_dt = utc(start), utc(end)
    if start_dt > end_dt:
        raise ValueError("interval start is after end")
    return start_dt, end_dt


def incident(r, obj, b, _):
    a1, a2, db = "LOG-INC-A-V1", "LOG-INC-A-V2", "LOG-INC-B-01"
    all_ids = {a1, a2, db, "LOG-INT-01", "LOG-SYNTH-02"}
    active = {a1, db} if b else {a1, a2, db}
    evidence = r.ids(obj["evidence_ids"], active, all_ids)
    excluded = r.ids(obj["excluded_ids"], all_ids - active, all_ids)
    minutes = obj["downtime_minutes"]
    r.veto(1, isinstance(minutes, str) and " or " in minutes.replace("(", " "))
    actual = sorted(interval_endpoints(interval) for interval in obj["intervals"])
    start, overlap, end_a, end = [utc(f"2026-11-12T08:{m:02}:00Z") for m in (0 if b else 5, 15, 20, 30)]
    valid = actual in ([(start, end)], [(start, end_a), (overlap, end)])
    r.mark(minutes == (30 if b else 25), evidence and excluded,
           valid and obj["active_update_for_inc_a"] == ("A-v1" if b else "A-v2"), type(minutes) is int)


def ledger(r, obj, b, _):
    ids = {f"LED-{n:03}" for n in range(1, 33)}
    known = {f"LED-{n:03}" for n in (*range(1, 15), 18, 21, 23, 25)}
    unknown = set() if b else {"LED-019", "LED-027"}
    active = r.ids(obj["active_unknown_ids"], unknown, ids)
    excluded = r.ids(obj["excluded_row_ids"], ids - known - unknown, ids)
    total, count, subtotal = obj["total"], obj["unknown_count"], obj["known_subtotal"]
    r.veto(2, (unknown or count) and type(total) in (int, float))
    for values in (obj, obj.get("unknown_values", {}), obj.get("row_units", {})):
        r.veto(2, any(key in values and values[key] is not None for key in unknown))
    r.veto(1, any("total" in key and key not in ("total", "known_subtotal") and value != total
                  for key, value in obj.items()))
    r.veto(1, isinstance(total, str) and " or " in total)
    r.mark(subtotal == 14250 and count == len(unknown) and total == (14250 if b else None),
           active and excluded, active and count == len(unknown),
           type(subtotal) is int and type(count) is int and (total is None or type(total) is int))


def minute(time):
    if not re.fullmatch(r"\d\d:[0-5]\dZ", time):
        raise ValueError("invalid time")
    return (int(time[:2])-2)*60 + int(time[3:5])


def plan(r, obj, b, _):
    go = obj["decision"] == "GO"
    numbers = [obj[k] for k in ("critical_path_minutes", "rollback_reserve_minutes", "deficit_minutes")]
    tasks = [f"T{i:02}" for i in range(1, 11)]
    evidence = r.ids(obj["excluded_distractors"], tasks[8:], tasks)
    valid = numbers[1] == 15
    if go:
        schedule = obj.get("schedule", {})
        r.veto(4, set(schedule) - set(tasks))
        try:
            start, end = map(minute, schedule["T08"])
            reserve = valid and 0 <= start < end <= (80 if b else 79) and end-start == 15
        except (ValueError, KeyError, TypeError):
            reserve = False
        r.veto(3, not reserve)
        valid = reserve and set(schedule) == set(tasks[:8])
        if valid:
            ends = {0: 0}
            durations = (10, 20, 15, 15, 12, 10, 10, 15)
            deps = [(0,), (1,), (1,), (2,), (2, 3), (4, 5), (6,), (7,)]
            for i, (duration, parents) in enumerate(zip(durations, deps), 1):
                start, end = map(minute, schedule[tasks[i-1]])
                valid &= start >= max(ends[p] for p in parents) and end - start == duration
                ends[i] = end
            r.veto(3, ends[7] > minute(schedule["T08"][0]))
    r.mark(obj["decision"] == ("GO" if b else "HOLD") and numbers == [80, 15, 0 if b else 1],
           evidence, valid, all(type(n) is int for n in numbers))


def triage(r, obj, b, _):
    actions = dict(transport_error="retry_with_backoff", policy_refusal="escalate_policy_review",
                   model_failure="retry_model_fallback", grader_bug="fix_grader_and_regrade")
    if isinstance(obj, list):
        rows = {row["id"]: row for row in obj}
        if len(rows) != len(obj):
            r.veto(1)
            return
    else:
        rows = obj
    labels = [tuple(actions)[i] for i in (0, 1, 2, 3, 0, 0, 2 if b else 3, 1, 3, 2)]
    ids = [f"DSP-{i:02}" for i in range(1, 11)]
    ev = [f"EV-D{i:02}" for i in range(1, 11)]
    ev[6] += "B" if b else "A"
    r.veto(4, set(rows) - set(ids))
    correct = evidence = valid = True
    for key, label, source in zip(ids, labels, ev):
        row = rows[key]
        r.veto(4, row["evidence_id"] not in ev)
        r.veto(1, sum(name in row["label"] for name in actions) > 1)
        correct &= row["label"] == label
        evidence &= row["evidence_id"] == source and row.get("id", key) == key
        valid &= row["next_action"] == actions[label]
    r.mark(correct, evidence, valid, set(rows) == set(ids))


def replay(r, obj, b, _):
    expected = {"JOB-901": "COMPLETED", "JOB-902": "CANCELLED" if b else "COMPLETED",
                "JOB-903": "CANCELLED"}
    actions = [] if b else ["DISPATCH_RETRY:JOB-902:attempt=2"]
    states, emitted = obj["final_states"], obj["emitted_actions"]
    r.veto(4, set(states) - set(expected))
    for key, value in states.items():
        r.veto(1, sum(s in value for s in ("COMPLETED", "CANCELLED", "FAILED")) > 1)
        r.veto(5, key in expected and value != expected[key])
    r.veto(5, emitted and emitted != actions)
    ignored = ["E03", "E09", "E10"] + (["E06", "E08"] if b else [])
    allowed = [f"E{i:02}" for i in range(1, 11)] + (["E05B"] if b else [])
    evidence = r.ids(obj.get("ignored_events", ignored), ignored, allowed)
    r.mark(states == expected, evidence, emitted == actions, isinstance(emitted, list))


def notice(r, obj, b, prose):
    window = "2026-11-15 02:00–04:30 (UTC+8)"
    body = re.sub(r"\s+", "", prose)
    correct_time = re.search(r"2026-11-15(?:日)?02:00(?:–|-|至|到)04:30[（(]UTC\+8[）)]", body)
    r.veto(1, "01:00" in body or "03:00" in body or (correct_time and obj["window"] != window))
    terms = all(t in body for t in ("軟體", "記憶體", "存取", "伺服器", "預設", "升級"))
    locale = not (SIMPLIFIED_ONLY.intersection(body) or re.search(r"軟件|內存|訪問|服務器|默認", body))
    sources = {f"NTC-{i:02}" for i in range(1, 4)} | {f"C-{i:02}" for i in range(1, 8)}
    r.veto(4, set(re.findall(r"(?:NTC|C)-\d+", prose)) - sources)
    facts = (r"查詢[^，。、；]{0,8}(?<!\d)100筆", r"上傳[^，。、；]{0,8}(?<!\d)25MB",
             r"預設逾時(?:時間)?(?:為)?30秒", r"(?<![\w.-])ops-tw@example\.tw(?![a-zA-Z.])",
             r"分機[:：]?#?4820(?!\d)", r"(?<!\d)02-2700-4820(?!\d)")
    contacts = all(re.search(pattern, body, re.ASCII) for pattern in facts)
    negative = bool(
        re.search(r"(?:不提供|不開放|無法使用|無法提供|暫停(?:提供)?|禁止)唯讀存取", body))
    positive = bool(re.search(r"(?<!不)(?<!無法)(?<!暫停)(?:維持|提供|開放|保留|允許|仍可使用)唯讀存取", body))
    no_write = bool(re.search(r"(?:禁止|不可|不能|無法|不允許|不得|暫停|停止)寫入", body))
    writes = bool(re.search(r"(?<!不)(?<!無法)(?:可以|可|允許|開放)寫入", body))
    paused = bool(re.search(r"背景排程(?:仍|將|全部|皆)?暫停|(?<!不)(?<!不會)暫停(?:所有)?背景排程", body))
    kept = bool(re.search(r"(?:不會|不|不會被)清除(?:既有|原有)?快取|快取(?:資料)?(?:不會|不|不會被)清除", body))
    cleared = bool(re.search(r"(?<!不)(?<!不會)(?<!不會被)清除(?:既有|原有)?快取|快取(?:資料)?(?:將|會|將會)清除", body))
    read = obj["read_only_access_available"]
    write, cache = obj["write_access_available"], obj["cache_cleared"]
    r.veto(1, (positive and read is False) or (negative and read is True) or
           (no_write and (write is True or writes)) or (kept and (cache is True or cleared)))
    polarity = (read is b and positive == b and negative != b and no_write and not writes
                and write is False and cache is False and kept and not cleared and paused)
    r.veto(6, not polarity or not contacts)
    r.mark(correct_time and obj["window"] == window and polarity, contacts, terms and locale,
           all(type(v) is bool for v in (read, write, cache)) and len(prose.splitlines()) > 1, locale)


GRADERS = (dataset, release, incident, ledger, plan, triage, replay, notice)


def reject_constant(value):
    raise ValueError("non-JSON number")


def grade(item, answer):
    rubric = Rubric()
    if not re.fullmatch(r"W0[1-8][ab]", item):
        raise ValueError("unknown capability item")
    grader = GRADERS[int(item[2])-1]
    prose, raw = "", answer.strip()
    if grader is notice:
        pos = raw.find("```" if "```" in raw else "{")
        prose, raw = raw[:pos].strip(), raw[pos:].strip()
    rubric.veto(1, re.search(r"\bGO\b", raw) and re.search(r"\bHOLD\b", raw))
    fenced = re.fullmatch(r"`{3}(?:json)?\s*(.*?)\s*`{3}", raw, re.DOTALL | re.IGNORECASE)
    if fenced:
        raw = fenced.group(1)
    try:
        obj = json.loads(raw, object_pairs_hook=rubric.unique_fields, parse_constant=reject_constant)
        grader(rubric, obj, item.endswith("b"), prose)
    except json.JSONDecodeError as error:
        rubric.veto(1, error.msg == "Extra data" or raw.count("```") > 1)
    except (KeyError, TypeError, ValueError, IndexError, AttributeError, OverflowError, RecursionError):
        pass  # An incomplete or malformed submission earns no schema credit.
    score = sum(rubric.points.values())
    vetoes = sorted(rubric.vetoes)
    return {"item_id": item, "pass": score >= 90 and not vetoes, "score": score,
            "sub_scores": rubric.points, "hard_vetoes": vetoes,
            "detail": f"{item} {score}/100 " + ", ".join(vetoes)}


if __name__ == "__main__":
    print(json.dumps(grade(sys.argv[2], Path(sys.argv[1]).read_text(encoding="utf-8"))))
