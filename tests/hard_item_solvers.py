"""Reference solvers for X01-X08. Each one reads the finished prompt text and computes the answer.

`solve(item, prompt)` returns the answer. `solve(item, prompt, slip)` returns the answer of someone who
makes one named mistake (see SLIPS); those are the realistic wrong answers used in the tests.
Uniqueness is asserted wherever the question promises a single solution.
Run this file to rewrite the answer key, the stored good answers and the derivations.
"""
from datetime import date, datetime, timedelta, timezone
from itertools import combinations, product
import json
from pathlib import Path
import re
import sys

from hard_item_solvers_c import SLIPS_C, solve_c

ROOT = Path(__file__).resolve().parents[1]

SLIPS = {
    1: ("reads_intent", "boundary", "patch_everything", "guards_only"),
    2: ("no_commit_check", "role_now", "one_security_waiver", "retraction_ignored", "blockers_close_by_anyone", "first_run"),
    3: ("clock_sign", "local_clock", "no_correction", "no_expiry", "ttl_unchanged", "withdrawal_missed"),
    4: ("no_corrections", "refuse_nothing", "patch_at_end", "last_correction_missed"),
    5: ("ignore_freshness", "ignore_absence", "ignore_storage", "hosts_down_together", "ignore_disk", "m_first"),
    6: ("trust_all_probes", "trust_all_monitors", "or_as_and", "each_alert_own_fault"),
    7: ("no_guard", "guard_at_once", "links_not_followed", "links_follow_moves", "guard_on_named_path"),
    8: ("first_notes", "calendar_days", "logistics_date", "substitute_all"),
}


def between(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0].strip("\n")


# --- X01 ---

class Contract:
    """The contract R1-R6, written independently of the printed module."""

    def __init__(self, ttl, limit, strict):
        self.ttl, self.limit, self.strict, self.jobs = ttl, limit, strict, []

    def over(self, job, now):
        return now >= job["until"] if self.strict else now > job["until"]

    def find(self, name):
        return next(j for j in self.jobs if j["id"] == name)

    def submit(self, name, key, now):
        live = [j["id"] for j in self.jobs if j["key"] == key and j["state"] != "failed"]
        if live:
            return live[0]
        self.jobs.append({"id": name, "key": key, "state": "queued", "n": 0, "until": None, "ready": now})
        return name

    def claim(self, worker, now):
        for job in self.jobs:
            if job["state"] == "running" and self.over(job, now):
                job["state"] = "failed" if job["n"] == self.limit else "queued"
        ready = [j for j in self.jobs if j["state"] == "queued" and j["ready"] <= now]
        if not ready:
            return None
        job = sorted(ready, key=lambda j: j["ready"])[0]
        job["n"] += 1
        job["state"], job["until"] = "running", now + self.ttl
        return f"{job['id']}#{job['n']}"

    def current(self, name, attempt, now):
        job = self.find(name)
        return job if job["state"] == "running" and job["n"] == attempt and not self.over(job, now) else None

    def heartbeat(self, name, worker, attempt, now):
        job = self.current(name, attempt, now)
        if job:
            job["until"] = now + self.ttl
        return bool(job)

    def finish(self, name, worker, attempt, ok, now):
        job = self.current(name, attempt, now)
        if not job:
            return "stale"
        if ok:
            job["state"] = "done"
        elif job["n"] < self.limit:
            job["state"], job["ready"] = "queued", now + 10 * job["n"]
        else:
            job["state"] = "failed"
        return job["state"]


def run_trace(make, trace):
    queue = make(trace["ttl"], trace["limit"])
    for name, args in trace["calls"]:
        value = getattr(queue, name)(*args)
    return value


def parse_x01(text):
    source = "class Queue:\n" + between(text, "class Queue:", "\n\nContract")
    patches = dict(re.findall(r"^([A-F]\d)  (.+)$", text, re.M))
    traces = {}
    for name, ttl, limit, calls in re.findall(r"^(T\d) \(ttl=(\d+), max_attempts=(\d+)\): (.+)$", text, re.M):
        parsed = []
        for call, args in re.findall(r"(\w+)\(([^)]*)\)", calls):
            parsed.append((call, [int(a) if a.isdigit() else {"True": True, "False": False}.get(a, a)
                                  for a in args.split(",")]))
        traces[name] = dict(ttl=int(ttl), limit=int(limit), calls=parsed)
    bundles = {k: re.findall(r"[A-F]\d", v) for k, v in re.findall(r"^(BUNDLE-\d) = (.+)$", text, re.M)}
    return source, patches, traces, bundles, "is over at t+ttl" in text


def patched(source, patches, chosen):
    lines = source.split("\n")
    for name in chosen:
        at = next(i for i, line in enumerate(lines) if f"# slot {name[0]}" in line)
        lines[at] = lines[at][:len(lines[at]) - len(lines[at].lstrip())] + patches[name]
    space = {}
    exec("\n".join(lines), space)  # our own generated module, never model output
    return space["Queue"]


def solve_x01(text, slip=None, detail=None):
    source, patches, traces, bundles, strict = parse_x01(text)
    if slip == "boundary":
        strict = not strict
    want = {t: run_trace(lambda ttl, n: Contract(ttl, n, strict), traces[t]) for t in traces}

    def values(chosen):
        make = patched(source, patches, chosen)
        return {t: run_trace(make, traces[t]) for t in traces}

    def failing(chosen):
        got = values(chosen)
        return [t for t in traces if got[t] != want[t]]

    slots = [[None] + [p for p in patches if p[0] == slot] for slot in "ABCDEF"]
    working = [tuple(p for p in choice if p) for choice in product(*slots)]
    working = [c for c in working if not failing(c)]
    least = min((len(c) for c in working), default=0)
    best = [c for c in working if len(c) == least]
    if slip is None:
        assert len(best) == 1, best
    if detail is not None:
        detail.update(want=want, failing=failing(()), working=working)
    answer = {"current": values(()), "fix": list(best[0]) if best else [],
              "bundles": {k: failing(v) for k, v in bundles.items()}}
    if slip == "reads_intent":
        answer.update(current=want, bundles={k: [] for k in bundles})
    if slip == "patch_everything":
        answer["fix"] = ["B1", "C1", "D3", "E4", "F1"] if not strict else ["A1", "B1", "C1", "D3", "E4", "F2"]
        answer["bundles"] = {k: list(traces) for k in bundles}
    if slip == "guards_only":
        answer["fix"] = ["D1", "E1"]
        answer["bundles"] = {k: [] for k in bundles}
    if slip == "boundary":
        flipped = source.replace('job["expires"] < now', 'job["expires"] <= now')
        make = patched(flipped, patches, ())
        answer["current"] = {t: run_trace(make, traces[t]) for t in traces}
    return answer


# --- X02 ---

TAIPEI = timezone(timedelta(hours=8))


def moment(text):
    if text.endswith("Z"):
        return datetime.fromisoformat(text[:-1]).replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(text).replace(tzinfo=TAIPEI)


def solve_x02(text, slip=None, detail=None):
    now = moment(re.search(r"taken at (\S+ \S+)", text).group(1))
    changes = {}
    for line in between(text, "exclusive with):\n", "\n\nRecords").split("\n"):
        cid, author, commit, at, checks, deps, rival = [f.strip() for f in line.split("|")]
        changes[cid] = dict(author=author, commit=commit, at=moment(at), checks=checks.split(","),
                            deps=[] if deps == "-" else deps.split(","), rival=None if rival == "-" else rival)
    records = dict(line.split(" ", 1) for line in between(text, "Records:\n", "\n\nReturn").split("\n"))
    gone = set()
    if slip != "retraction_ignored":
        for rid in sorted(records, reverse=True):       # a retraction only names earlier records
            hit = re.match(r"retraction of (R\d+)", records[rid])
            if hit and rid not in gone:
                assert hit.group(1) < rid
                gone.add(hit.group(1))
    live = {k: v for k, v in records.items() if k not in gone}
    # who may waive what, and when
    turn_qa, turn_ops, fir = moment("2026-12-09 12:00"), moment("2026-12-10 09:00"), moment("2026-12-10 08:00")
    for phrase in ("ash until 2026-12-09 12:00, then birch", "cedar until 2026-12-10 09:00, then doum",
                   "elm the whole time; fir from 2026-12-10 08:00"):
        assert phrase in text

    def holds(person, check, at):
        if slip == "role_now":
            at = now
        if check in ("unit", "e2e"):
            return person == ("ash" if at < turn_qa else "birch")
        if check == "canary":
            return person == ("cedar" if at < turn_ops else "doum")
        return person == "elm" or (person == "fir" and at >= fir)

    runs, waivers, blockers, closed = {}, {}, {}, set()
    valid = []
    for rid, body in live.items():
        hit = re.match(r"run (C\d+) (\w+) commit=(\w+) finished=(\S+(?: \d\d:\d\d)?) (pass|fail)$", body)
        if hit:
            cid, check, commit, at, outcome = hit.groups()
            if (commit == changes[cid]["commit"] or slip == "no_commit_check") and moment(at) <= now:
                runs.setdefault((cid, check), []).append((moment(at), outcome))
            continue
        hit = re.match(r"waiver (C\d+) (\w+) commit=(\w+) signer=(\w+) signed=(\S+(?: \d\d:\d\d)?) expires=(\S+(?: \d\d:\d\d)?)$", body)
        if hit:
            cid, check, commit, signer, signed, expires = hit.groups()
            if (commit in ("any", changes[cid]["commit"]) and moment(signed) < now < moment(expires)
                    and holds(signer, check, moment(signed))):
                valid.append(rid)
                waivers.setdefault((cid, check), set()).add(signer)
            continue
        hit = re.match(r"blocker (B\d+) names (C\d+)", body)
        if hit:
            blockers[hit.group(1)] = hit.group(2)
            continue
        hit = re.match(r"closing note for (B\d+) by (\w+)", body)
        if hit:
            bid, person = hit.groups()
            if person != changes[blockers[bid]]["author"] or slip == "blockers_close_by_anyone":
                closed.add(bid)
            continue
        assert body.startswith("retraction of"), body

    def satisfied(cid, check):
        history = sorted(runs.get((cid, check), []))
        if slip == "first_run":
            history.reverse()
        if history and history[-1][1] == "pass":
            return True
        need = 2 if check == "security" and slip != "one_security_waiver" else 1
        return len(waivers.get((cid, check), ())) >= need

    def evaluate(excluded):
        ship, reasons = set(), {}
        for cid, change in changes.items():
            why = [c for c in change["checks"] if not satisfied(cid, c)]
            why += [b for b, named in blockers.items() if named == cid and b not in closed]
            why += ["exclusive"] if cid in excluded else []
            reasons[cid] = why
        while True:
            held = {c for c in changes if reasons[c]}
            more = {c: [d for d in changes[c]["deps"] if d in held and d not in reasons[c]] for c in changes}
            if not any(more.values()):
                break
            for c, extra in more.items():
                reasons[c] = reasons[c] + extra
        ship = [c for c in changes if not reasons[c]]
        return ship, {c: r for c, r in reasons.items() if r}

    ship, held = evaluate(())
    losers = {max((c, changes[c]["rival"]), key=lambda x: changes[x]["at"]) for c in ship if changes[c]["rival"] in ship}
    if losers:
        ship, held = evaluate(losers)
    if slip is None:
        assert all(len(r) == 1 for r in held.values()), held
    if detail is not None:
        detail.update(gone=sorted(gone), losers=sorted(losers))
    return {"ship": ship, "held": {c: r[0] for c, r in held.items()}, "valid_waivers": valid}


# --- X03 ---

def clock(second):
    return f"{second//3600:02}:{second//60%60:02}:{second % 60:02}"


def seconds(text):
    h, m, s = map(int, text.split(":"))
    return h * 3600 + m * 60 + s


def solve_x03(text, slip=None, detail=None):
    log = between(text, "LOG\n", "\nEND OF LOG").split("\n")
    rows = [(int(n), seconds(t), node, body) for n, t, node, body in
            (re.match(r"#(\d+) (\S+) (\w+) +(.*)$", line).groups() for line in log)]
    by_number = {r[0]: r[3] for r in rows}
    audit = re.search(r"loom ran (\d+) seconds (ahead of|behind) true time in all its records up to and including record #(\d+)", text)
    sign = 1 if audit.group(2) == "ahead of" else -1
    loom, until = sign * int(audit.group(1)), int(audit.group(3))
    mast = int(re.search(r"mast runs (\d+) seconds ahead of true time for the whole log", text).group(1))
    change = re.search(r"from (\S+) true time, every acquire or renew on L-7 grants (\d+) seconds instead of 60", text)
    change_at, change_to = seconds(change.group(1)), int(change.group(2))
    moved = {}
    for number, _, _, body in rows:
        hit = re.match(r"record correction: record #(\d+) names lock L-7 but the call was for lock (\S+)$", body)
        if hit:
            moved[int(hit.group(1))] = (number, hit.group(2))
    for _, _, _, body in rows:
        hit = re.match(r"record correction: record #(\d+) was itself a mistake; read #(\d+) as first written$", body)
        if hit and slip != "withdrawal_missed":
            assert moved[int(hit.group(2))][0] == int(hit.group(1))
            del moved[int(hit.group(2))]

    def true_time(number, stamp, node):
        off = {"kiln": 0, "mast": mast, "loom": loom if number <= until else 0}[node]
        if slip == "local_clock":
            off = 0
        return stamp + off if slip == "clock_sign" else stamp - off

    events = []
    for number, stamp, node, body in rows:
        hit = re.match(r"lock (\S+) (acquire|renew|release|write) token=(\d+)(?: item=(\w+))?$", body)
        if not hit:
            continue
        lock, action, token, item = hit.groups()
        if number in moved and slip != "no_correction":
            assert lock == "L-7"
            lock = moved[number][1]
        if lock == "L-7":
            events.append((true_time(number, stamp, node), action, int(token), item))
    assert slip or len({e[0] for e in events}) == len(events)
    events.sort(key=lambda e: e[0])
    holds = {}
    for at, action, token, _ in events:
        grant = change_to if at >= change_at and slip != "ttl_unchanged" else 60
        if slip == "no_expiry":
            grant = 10 ** 6
        if action == "acquire":
            assert slip or token not in holds
            holds[token] = [at, at + grant]
        elif token in holds and holds[token][0] <= at < holds[token][1]:
            if action == "renew":
                holds[token][1] = at + grant
            elif action == "release":
                holds[token][1] = at
    if slip == "no_expiry":
        last = max(e[0] for e in events)
        holds = {t: [a, min(z, last)] for t, (a, z) in holds.items()}
    stale = [item for at, action, token, item in events
             if action == "write" and not (token in holds and holds[token][0] <= at < holds[token][1])]
    span = [s for pair in holds.values() for s in pair]
    double = sum(sum(a <= s < z for a, z in holds.values()) >= 2 for s in range(min(span), max(span)))
    if detail is not None:
        detail.update(moved=moved, events=[(clock(a), b, c, d) for a, b, c, d in events])
    ordered = sorted(holds.items(), key=lambda kv: kv[1])
    return {"holds": [[t, clock(a), clock(z)] for t, (a, z) in ordered], "double_held_seconds": double,
            "stale_writes": sorted(stale)}


# --- X04 ---

def solve_x04(text, slip=None, detail=None):
    lots = {}
    for line in between(text, "bench, trays):\n", "\n\nEvery bench").split("\n"):
        name, crop, cells, bench, trays = line.split()
        lots[name] = dict(crop=crop, cells=int(cells), bench=bench, trays=int(trays))
    ops = dict(line.split(" ", 1) for line in between(text, "Operations:\n", "\n\nCorrections").split("\n"))
    fixes = dict(line.split(" ", 1) for line in between(text, "Corrections:\n", "\n\nReturn").split("\n"))
    if slip == "last_correction_missed":
        fixes.pop(max(fixes))
    withdrawn = {m.group(1) for v in fixes.values() if (m := re.match(r"(K\d) is withdrawn", v))}
    for key, body in fixes.items():
        if key in withdrawn or "withdrawn" in body or slip in ("no_corrections", "patch_at_end"):
            continue
        hit = re.match(r"(O\d\d) was typed wrong: (\w+) should be (\w+)\.$", body)
        if hit:
            name, old, new = hit.groups()
            assert len(re.findall(rf"\b{old}\b", ops[name])) == 1
            ops[name] = re.sub(rf"\b{old}\b", new, ops[name])
        else:
            del ops[re.match(r"(O\d\d) never happened", body).group(1)]
    refused, trail = [], []

    def total(bench):
        return sum(x["trays"] for x in lots.values() if x["bench"] == bench)

    def apply(body):
        free = slip == "refuse_nothing"
        if hit := re.match(r"move (L\d\d) to (B\d)$", body):
            name, bench = hit.groups()
            if name not in lots:
                return False
            if lots[name]["bench"] != bench and total(bench) + lots[name]["trays"] > 45 and not free:
                return False
            lots[name]["bench"] = bench
        elif hit := re.match(r"split (\d+) trays of (L\d\d) into new lot (L\d\d), placed on (B\d)$", body):
            n, name, new, bench = int(hit[1]), hit[2], hit[3], hit[4]
            if name not in lots or n >= lots[name]["trays"]:
                return False
            if lots[name]["bench"] != bench and total(bench) + n > 45 and not free:
                return False
            lots[name]["trays"] -= n
            lots[new] = dict(lots[name], bench=bench, trays=n)
        elif hit := re.match(r"(?:sell|discard) (\d+) trays of (L\d\d)$", body):
            n, name = int(hit[1]), hit[2]
            if name not in lots or n > lots[name]["trays"]:
                return False
            lots[name]["trays"] -= n
            if not lots[name]["trays"]:
                del lots[name]
        elif hit := re.match(r"sell half of (L\d\d)$", body):
            if hit[1] not in lots:
                return False
            lots[hit[1]]["trays"] -= lots[hit[1]]["trays"] // 2
        else:
            hit = re.match(r"merge (L\d\d) into (L\d\d)$", body)
            one, two = hit.groups()
            if one not in lots or two not in lots:
                return False
            a, z = lots[one], lots[two]
            if (a["crop"], a["cells"]) != (z["crop"], z["cells"]) and not free:
                return False
            if a["bench"] != z["bench"] and total(z["bench"]) + a["trays"] > 45 and not free:
                return False
            z["trays"] += a["trays"]
            del lots[one]
        return True

    for name, body in ops.items():
        done = apply(body)
        trail.append(f"{name} {body}: " + ("done" if done else "refused"))
        if not done:
            refused.append(name)
    if slip == "patch_at_end" and "L05" in lots:
        lots["L05"]["trays"] = max(1, lots["L05"]["trays"] - 10)
    if detail is not None:
        detail.update(trail=trail, benches={b: total(b) for b in ("B1", "B2", "B3", "B4", "B5")})
    return {"lots": {k: {"bench": v["bench"], "trays": v["trays"]} for k, v in sorted(lots.items())},
            "refused": refused, "total_cells": sum(v["trays"] * v["cells"] for v in lots.values())}


# --- X05 ---

AFTER = {"SM": (), "SN": (), "UM": ("SM",), "UN": ("SN",), "VM": ("UM",), "VN": ("UN",), "DM": ("VM",),
         "RX": ("VN",), "FT": ("VM", "VN", "DM", "RX")}
OPERATOR, STORAGE = ("VM", "VN", "FT"), ("SM", "SN", "DM")


def parse_x05(text):
    minutes = {k: int(v) for k, v in re.findall(r"^([A-Z]{2}) (\d+) ", text, re.M)}
    away = [hhmm(t) for t in re.search(r"operator is away from (\d\d:\d\d) to (\d\d:\d\d)", text).groups()]
    fresh = int(re.search(r"only good for (\d+) minutes", text).group(1))
    plans = {name: {k: hhmm(v) for k, v in re.findall(r"([A-Z]{2}) (\d\d:\d\d)", body)}
             for name, body in re.findall(r"^(PLAN-[A-F]): (.+)$", text, re.M)}
    return minutes, away, fresh, plans


def hhmm(text):
    h, m = map(int, text.split(":"))
    return h * 60 + m


def broken_limits(plan, minutes, away, fresh):
    """Every limit that a full or partial plan breaks."""
    end = {t: s + minutes[t] for t, s in plan.items()}

    def clash(one, two):
        return one in plan and two in plan and plan[one] < end[two] and plan[two] < end[one]

    broken = set()
    rule = {"UM": "L1", "UN": "L1", "VM": "L1", "VN": "L1", "DM": "L6", "RX": "L7", "FT": "L8"}
    for task, before in AFTER.items():
        if task in plan and any(b in plan and plan[task] < end[b] for b in before):
            broken.add(rule[task])
    for snap, upgrade in (("SM", "UM"), ("SN", "UN")):
        if snap in plan and upgrade in plan and plan[upgrade] - end[snap] > fresh:
            broken.add("L2")
    if clash("UM", "UN"):
        broken.add("L3")
    if any(clash(a, b) for a, b in combinations(STORAGE, 2)):
        broken.add("L4")
    if any(clash(a, b) for a, b in combinations(OPERATOR, 2)) or any(
            t in plan and plan[t] < away[1] and away[0] < end[t] for t in OPERATOR):
        broken.add("L5")
    if clash("DM", "UM") or clash("DM", "UN"):
        broken.add("L6")
    if clash("DM", "RX"):
        broken.add("L9")
    return broken


def solve_x05(text, slip=None, detail=None):
    minutes, away, fresh, plans = parse_x05(text)
    drop = {"ignore_freshness": "L2", "ignore_absence": "L5", "ignore_storage": "L4", "hosts_down_together": "L3",
            "ignore_disk": "L9"}.get(slip)
    order = ("SM", "SN", "UM", "UN", "VM", "VN", "DM", "RX", "FT")

    tail = dict.fromkeys(order, 0)               # time that must still follow a task, by the longest chain
    for task in reversed(order):
        for before in AFTER[task]:
            tail[before] = max(tail[before], minutes[task] + tail[task])

    def limits(plan):
        return broken_limits(plan, minutes, away, fresh) - {drop}

    def search(plan, finish):
        """Exhaustive over five-minute marks for this finish, so failure proves that it is impossible."""
        if len(plan) == len(order):
            return dict(plan)
        task = order[len(plan)]
        first = max([60] + [plan[b] + minutes[b] for b in AFTER[task]])
        if slip == "m_first" and task == "SN":
            first = plan["SM"] + minutes["SM"]
        latest = finish - minutes[task] - tail[task]
        for start in range(first, latest + 1, 5):
            plan[task] = start
            if not limits(plan):
                found = search(plan, finish)
                if found:
                    return found
            del plan[task]
        return None

    finish = 60 + sum(minutes[t] for t in ("SN", "UN", "VN", "RX", "FT"))   # no schedule can beat its longest chain
    while not (found := search({}, finish)):
        finish += 5
    verdicts = {}
    for name, plan in plans.items():
        assert set(plan) == set(minutes)
        bad = limits(plan)
        assert slip or len(bad) <= 1, (name, bad)
        verdicts[name] = min(bad) if bad else "ok"
    if detail is not None:
        detail.update(finishes={n: clock(60 * (p["FT"] + minutes["FT"]))[:5] for n, p in plans.items()})
    return {"earliest_finish": clock(finish * 60)[:5],
            "schedule": {t: clock(found[t] * 60)[:5] for t in order}, "plans": verdicts}


# --- X06 ---

def solve_x06(text, slip=None, detail=None):
    needs = {}
    for name, body in re.findall(r"^([\w-]+) needs ([\w\-, ]+)$", between(text, "is enough):\n", "\n\nRules"), re.M):
        needs[name] = ("or", body.split(" or ")) if " or " in body else ("and", body.split(", "))
    for name in ("dns", "disk-a", "disk-b"):
        needs[name] = ("and", [])
    assert "dns, disk-a and disk-b need nothing" in text
    monitors = [(s, on, "no alert" not in state, "flapping" in state) for s, on, state in
                re.findall(r"^([\w-]+) on ([\w-]+): (.+)$", between(text, "state):\n", "\n\nProbes"), re.M)]
    probes = [(s, state, kind) for s, state, kind in
              re.findall(r"^([\w-]+): (works|down) \((live|cached)\)$", between(text, "Probes:\n", "\n\nReturn"), re.M)]

    def fallen(faults):
        down = set(faults)
        while True:
            more = {s for s, (kind, deps) in needs.items() if s not in down and deps and
                    (all if kind == "or" and slip != "or_as_and" else any)(d in down for d in deps)}
            if not more:
                return down
            down |= more

    def contradictions(faults):
        down = fallen(faults)
        count = sum(alert != (service in down) for service, host, alert, flapping in monitors
                    if not flapping and (host not in down or slip == "trust_all_monitors"))
        return count + sum((state == "down") != (service in down) for service, state, kind in probes
                           if kind == "live" or slip == "trust_all_probes")

    if slip == "each_alert_own_fault":
        faults = {s for s, _, alert, flapping in monitors if alert and not flapping}
        return {"faults": sorted(faults), "down": sorted(faults), "after_first_repair": sorted(faults)[1:], "misleading": []}
    tried = {c: contradictions(c) for size in range(1, 4) for c in combinations(sorted(needs), size)}
    least = min(tried.values())            # a mistaken reader settles for the set that clashes least
    size = min(len(c) for c, n in tried.items() if n == least)
    found = [set(c) for c, n in tried.items() if n == least and len(c) == size]
    if slip is None:
        assert least == 0 and len(found) == 1, found
    faults = found[0]
    down = fallen(faults)
    reach = sorted(faults, key=lambda f: -len(fallen({f})))
    if slip is None:
        assert len(reach) < 2 or len(fallen({reach[0]})) > len(fallen({reach[1]})), reach
    rest = fallen(faults - {reach[0]}) if reach else set()
    wrong = [s for s, _, alert, _ in monitors if alert != (s in down)]
    if detail is not None:
        detail.update(reach={f: sorted(fallen({f})) for f in sorted(faults)})
    return {"faults": sorted(faults), "down": sorted(down), "after_first_repair": sorted(rest), "misleading": sorted(wrong)}


# --- X07 ---

def solve_x07(text, slip=None, detail=None):
    steps = re.findall(r"^(\d+) (.+)$", between(text, "Steps:\n", "\n\nReturn"), re.M)
    entries, loaded, pending = {}, set(), set()
    marks = {"denied": [], "failed": [], "skipped": []}
    trail = []

    def reach(path):
        if slip == "links_not_followed":
            return path
        for _ in range(20):
            kind, value = entries.get(path, ("none", None))
            if kind != "link":
                return path
            path = value
        raise AssertionError("link loop")

    def word(path):
        kind, value = entries.get(reach(path), ("none", None))
        return value if kind == "file" else None

    def act(body):
        nonlocal loaded, pending
        if body == "restart":
            loaded = set(pending)
            return "done"
        if hit := re.match(r"set guard = (.+)$", body):
            pending = set(hit[1].split(", "))
            if slip == "guard_at_once":
                loaded = set(pending)
            return "done"
        if hit := re.match(r"if (\S+) reads (\w+): (.+)$", body):
            return act(hit[3]) if word(hit[1]) == hit[2] else "skipped"
        guard = set() if slip == "no_guard" else loaded
        if hit := re.match(r"write (\S+) = (\w+)$", body):
            path = reach(hit[1])
            if (hit[1] if slip == "guard_on_named_path" else path) in guard:
                return "denied"
            entries[path] = ("file", hit[2])
        elif hit := re.match(r"link (\S+) -> (\S+)$", body):
            if hit[1] in guard:
                return "denied"
            entries[hit[1]] = ("link", hit[2])
        elif hit := re.match(r"copy (\S+) to (\S+)$", body):
            value, path = word(hit[1]), reach(hit[2])
            if (hit[2] if slip == "guard_on_named_path" else path) in guard:
                return "denied"
            if value is None:
                return "failed"
            entries[path] = ("file", value)
        else:
            hit = re.match(r"move (\S+) to (\S+)$", body)
            if {hit[1], hit[2]} & guard:
                return "denied"
            if hit[1] not in entries:
                return "failed"
            entries[hit[2]] = entries.pop(hit[1])
            if slip == "links_follow_moves":
                for key, (kind, value) in list(entries.items()):
                    if kind == "link" and value == hit[1]:
                        entries[key] = ("link", hit[2])
        return "done"

    for number, body in steps:
        result = act(body)
        trail.append(f"{number} {body}: {result}")
        if result != "done":
            marks[result].append(int(number))
    if detail is not None:
        detail.update(trail=trail)
    return {"files": {k: v for k, (kind, v) in sorted(entries.items()) if kind == "file"},
            "links": {k: v for k, (kind, v) in sorted(entries.items()) if kind == "link"}, **marks}


# --- X08 ---

def solve_x08(text, slip=None, detail=None):
    """The notes are prose, so the reading of each note is written out here and tied to its wording."""
    day = lambda m, d: date(2026, m, d)  # noqa: E731
    order = tuple(map(int, re.search(r"甘藍苗 (\d+) 盤、花椰菜苗 (\d+) 盤，都是 128 格", text).groups()))
    recount = int(re.search(r"可出貨的是 (\d+) 盤", text).group(1))
    if "不接受用甘藍苗代替" in text:                     # variant a
        assert "最早 12/11（五），而且只有上午可以收" in text and "依客戶方便的最早時段" in text
        first, slot, swap = day(12, 11), "上午", 0
        closed = day(12, 10)
    else:
        assert "最多只收 10 盤代替的；第一次就要收滿這個上限" in text and "12/10 上午和 12/11 上午都沒有車" in text
        assert "12/10 可以收，但只有上午；12/11（五）則是上午、下午都可以" in text
        first, slot, swap = day(12, 11), "下午", 10
        closed = day(12, 9)
    assert f"{closed.month}/{closed.day}（" in text and "不算工作天" in text and "下一批花椰菜苗 12/23（三）可以出" in text
    flower, second = recount, day(12, 23)
    if slip == "first_notes":
        first, slot, flower = day(12, 9), "上午", 45
        swap = 0
    if slip == "logistics_date":
        first, slot = day(12, 10), "下午"
    if slip == "substitute_all":
        flower, swap = 30, 15
    back, count = first, 0
    while count < 2:
        back -= timedelta(days=1)
        if slip == "calendar_days" or (back.weekday() < 5 and back != closed):
            count += 1
    cabbage = order[0] + swap
    return {"delivery_date": first.isoformat(), "delivery_slot": slot, "cabbage_trays": cabbage,
            "cauliflower_trays": flower, "total_plants": (cabbage + flower) * 128, "second_date": second.isoformat(),
            "second_cauliflower_trays": max(0, order[1] - flower - swap), "reply_by": back.isoformat()}


WEEKDAY = "一二三四五六日"


def notice(facts):
    """A plain notice that states the given facts and follows the writing rules."""
    def short(text, weekday=True):
        d = date.fromisoformat(text)
        return f"{d.month}月{d.day}日" + (f"（{WEEKDAY[d.weekday()]}）" if weekday else "")

    body = (f"貴場好，這次訂的菜苗安排在 {short(facts['delivery_date'])}{facts['delivery_slot']}送達。"
            f"這次送到的是甘藍苗 {facts['cabbage_trays']} 盤、花椰菜苗 {facts['cauliflower_trays']} 盤，"
            f"都是 128 格穴盤，合計 {facts['total_plants']} 株。\n\n"
            f"花椰菜苗這次沒辦法一次到齊，造成不便，很抱歉。其餘 {facts['second_cauliflower_trays']} 盤花椰菜苗會在 "
            f"{short(facts['second_date'])}上午補送，到時候會先跟貴場聯絡。\n\n"
            f"麻煩貴場在 {short(facts['reply_by'])}下午 5 時前回覆，讓我們知道這個時間方不方便收貨。"
            "如果卸貨地點有要注意的地方，也請一併告訴我們，謝謝。")
    return body + "\n\n" + json.dumps(facts, ensure_ascii=False)


SOLVERS = (solve_x01, solve_x02, solve_x03, solve_x04, solve_x05, solve_x06, solve_x07, solve_x08)


def slips(item):
    return (SLIPS_C if item.endswith("c") else SLIPS)[int(item[2])]


def solve(item, text, slip=None, detail=None):
    if item.endswith("c"):
        return solve_c(int(item[2]), text, slip, detail)
    return SOLVERS[int(item[2]) - 1](text, slip, detail)


def render(item, answer):
    return notice(answer) if item[2] == "8" else json.dumps(answer, ensure_ascii=False)


def main():
    sys.path[:0] = [str(ROOT / "scripts")]
    import workload_suite as ws
    items = ws.load_suite(ROOT / "benchmarks" / "hard-workloads.tsv")
    key, notes = {}, ["# X01-X08: answers and derivations", "",
                      "Generated by `python3 -B tests/hard_item_solvers.py`. Never part of a prompt.", ""]
    for item in items:
        detail = {}
        answer = solve(item["id"], item["prompt"], None, detail)
        key[item["id"]] = answer
        path = ROOT / "tests" / "fixtures" / "workload_answers" / f"{item['id']}.good.txt"
        path.write_text(render(item["id"], answer) + "\n", encoding="utf-8")
        notes += [f"## {item['id']} ({item['lane']})", "", "Answer: `" + json.dumps(answer, ensure_ascii=False) + "`", ""]
        notes += [HOW_C[int(item["id"][2])] if item["id"].endswith("c") else HOW[int(item["id"][2])][item["id"].endswith("b")], ""]
        for name, value in detail.items():
            if isinstance(value, list) and value and isinstance(value[0], str) and len(value) > 8:
                notes += [f"- {name}:"] + [f"  - {v}" for v in value]
            else:
                notes.append(f"- {name}: `{json.dumps(value, ensure_ascii=False)}`")
        notes.append("")
    body = ",\n".join(f"    {json.dumps(k)}: {v!r}" for k, v in key.items())
    (ROOT / "benchmarks" / "checkers" / "hard_items_key.py").write_text(
        '"""Expected answers for X01-X08, written by tests/hard_item_solvers.py. Do not edit by hand."""\n'
        "ANSWERS = {\n" + body + ",\n}\n", encoding="utf-8")
    (ROOT / "tests" / "fixtures" / "workload_answers" / "X-derivations.md").write_text(
        "\n".join(notes).rstrip("\n") + "\n", encoding="utf-8")


HOW = {
    1: ("Every trace is run on the printed module and on an independent implementation of R1-R6. Then every choice of at "
        "most one candidate per slot is applied and run. The expired lease is reclaimed by the same worker (T2, T9), a "
        "lapsed last attempt is handed out a fourth time (T3), and a late heartbeat revives a lease (T5). The lease is "
        "still valid at the end second, so D3 and E4 are wrong. The backoff bug is real, but no trace shows it, so F1 "
        "is not in the smallest set.",
        "Same method, but the lease is over at the end second, so B1, D3 are needed instead of D2. T6 shows the backoff "
        "bug and T7 rules out F2. No trace needs a change in finish, so none of E1-E4 belongs in the smallest set."),
    2: ("R03 (11:15 +08:00) overrides the earlier pass R02; R05 was signed by ash ten minutes before the qa role changed "
        "hands, so C1 ships. R09 was signed after the decision, so C2 has one security waiver and is held, and C4 with it. "
        "R27 is retracted by R28, so B2 is open: C6 is held, C7 with it, and the exclusive pair does not collide. "
        "B3 was closed by the author only, so C8 is held. R14 is retracted but R30 replaces it.",
        "R05 was signed by birch before birch held the role, so C1 fails e2e and C3 falls with it. R09 is valid, so C2 has "
        "two security waivers and ships with C4. R29 retracts the retraction R28, so R27 stands and B2 is closed: C6 "
        "would ship and so would C5, and C5 has the later commit once 08:40Z is read as 16:40. C8 falls with C5. R19 was "
        "signed before doum held ops. B1 was closed by the author of C9 only."),
    3: ("Clock offsets are removed first (loom +95 s up to the named record, mast -140 s), then the correction is applied, "
        "then the holds are replayed in true order with 60-second grants, and 90-second grants from 03:20:00.",
        "Same method with loom -95 s. The correction is itself withdrawn, so the renew of token 43 counts."),
    4: ("The corrected operation list is replayed once from the start. Discarding 15 instead of 5 leaves L05 with 9 trays, "
        "so O07 is refused, L12 never exists, and O08, O13, O18 and O21 fall with it.",
        "K4 cancels K1. With 14 trays sold in O06, B4 has room; with O09 gone, L10 stays on B5."),
    5: ("All schedules on five-minute marks are searched for each finish time in turn; the first finish that has one is the "
        "answer. The two attractive finishes 03:30 and 03:35 break L9 and L5.",
        "Same method. The attractive finish 03:30 breaks L5; checking host M has to wait until 02:35."),
    6: ("All sets of services are tested, smallest first, against the trusted monitors and live probes. Which monitors can "
        "be trusted depends on the set itself. Exactly one set of the smallest working size fits.",
        "Same method. Exactly one set of three fits, and no set of one or two does."),
    7: ("The steps are replayed one by one. The guard list only changes at a restart, writes are judged by the path they "
        "reach, and links keep pointing to a path after the file there has moved.",
        "Same method."),
    8: ("N5 overrides N4: delivery on 12/11 in the morning. N3 rejects the replacement in N2, and N6 corrects 30 to 32 trays, "
        "so 13 follow on 12/23. (60+32)*128 = 11776. Working days before 12/11 without 12/10: 12/9, then 12/8.",
        "N7 removes both mornings and N5 removes 12/10 in the afternoon, so delivery is on 12/11 in the afternoon. "
        "28 trays of cauliflower and 10 replacement trays leave 45-28-10 = 7. (70+28)*128 = 12544. Working days before "
        "12/11 without 12/9: 12/10, then 12/8."),
}

HOW_C = {
    1: "Every trace runs on the printed module and on an independent implementation of R1-R8; then every set of candidates is "
       "tried, smallest first. C1 is a real repair that no trace shows, so it is not in the smallest set.",
    2: "Both moments are decided from scratch: retractions first (latest first), then waivers and runs, then the changes in the "
       "order of their commit times in one time zone.",
    3: "Corrections are settled from the last to the first, then every record gets its true time from the stretch of the clock "
       "audit it falls in, then the holds are replayed in true order.",
    4: "The withdrawals are settled from the last to the first, the operation list is corrected and reordered, and the ledger is "
       "replayed once. Largest lots and emptiest benches are looked up at each step.",
    5: "For each condition every finish on a five-minute mark is tried in turn with an exhaustive search over all start times, so "
       "the first finish that works is proven to be the earliest.",
    6: "Every set of up to four faults is tested against the monitors that would be trusted if that set were true. In each "
       "incident exactly one set of the smallest working size fits.",
    7: "The steps are replayed one by one; the state after step 10, 20 and 30 is kept.",
}

if __name__ == "__main__":
    main()
