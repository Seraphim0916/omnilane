"""Reference solvers for variant c of X01-X07. They read the finished prompt text and share no data with the builder.

`solve_c(number, text, slip, detail)` works like `solve` in hard_item_solvers.py; SLIPS_C names the usual mistakes.
"""
from datetime import datetime, timedelta, timezone
from itertools import combinations, product
import re


# --- X01c ---


def between(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0].strip("\n")


class Lease:
    """R1-R8 of X01c, written independently of the printed module."""

    def __init__(self, ttl, limit, cap, slip=None):
        self.ttl, self.limit, self.cap, self.slip, self.jobs = ttl, limit, cap, slip, []

    def over(self, job, now):
        return now > job["end"] if self.slip == "boundary" else now >= job["end"]

    def submit(self, name, key, rank, now):
        for job in self.jobs:
            if job["key"] == key and job["state"] != "failed":
                return
        self.jobs.append(dict(id=name, key=key, rank=rank, at=len(self.jobs), ready=now, state="queued", n=0, end=0))

    def claim(self, worker, now):
        for job in self.jobs:
            if job["state"] == "running" and self.over(job, now):
                job["state"] = "failed" if job["n"] == self.limit and self.slip != "no_last_attempt" else "queued"
        if len([j for j in self.jobs if j["state"] == "running" and j["who"] == worker]) >= self.cap:
            return
        ready = [j for j in self.jobs if j["state"] == "queued" and j["ready"] <= now]
        ready.sort(key=lambda j: (0 if self.slip == "rank_ignored" else -j["rank"], j["ready"], j["at"]))
        if ready:
            ready[0].update(state="running", who=worker, n=ready[0]["n"] + 1, begin=now, end=now + self.ttl)

    def current(self, name, n, now):
        for job in self.jobs:
            if job["id"] == name and job["state"] == "running" and job["n"] == n and not self.over(job, now):
                return job
        return None

    def heartbeat(self, name, worker, n, now):
        job = self.current(name, n, now)
        if job:
            job["end"] = now + self.ttl
            if self.slip != "no_ceiling":
                job["end"] = min(job["end"], job["begin"] + 2 * self.ttl)

    def finish(self, name, worker, n, ok, now):
        job = self.current(name, n, now)
        if job and ok:
            job["state"] = "done"
        elif job and job["n"] == self.limit:
            job["state"] = "failed"
        elif job:
            job.update(state="queued", ready=now + 10 * (1 if self.slip == "flat_backoff" else job["n"]))

    def show(self):
        return " ".join(f"{j['id']}={j['state']}#{j['n']}@{j['end']}" for j in self.jobs)


def play(make, trace):
    queue = make(trace["ttl"], trace["limit"], trace["cap"])
    for name, args in trace["calls"]:
        getattr(queue, name)(*args)
    return queue.show()


def parse(text):
    source = "class Queue:\n" + between(text, "class Queue:", "\n\nContract")
    patches = dict(re.findall(r"^([A-I]\d)  (.+)$", text, re.M))
    traces = {}
    for name, ttl, limit, cap, calls in re.findall(
            r"^(T\d+) \(ttl=(\d+), max_attempts=(\d+), cap=(\d+)\): (.+)$", text, re.M):
        traces[name] = dict(ttl=int(ttl), limit=int(limit), cap=int(cap), calls=[
            (call, [int(a) if a.isdigit() else {"True": True, "False": False}.get(a, a) for a in args.split(",")])
            for call, args in re.findall(r"(\w+)\(([^)]*)\)", calls)])
    return source, patches, traces


def factory(source, patches):
    """Builds patched classes from cached methods, so that thousands of combinations stay quick."""
    methods, cache = re.split(r"\n\n(?=    def )", source), {}

    def build(chosen):
        members = {}
        for text in methods:
            mine = tuple(p for p in chosen if f"# slot {p[0]}" in text)
            if (text, mine) not in cache:
                lines = text.split("\n")
                for p in mine:
                    at = next(i for i, line in enumerate(lines) if f"# slot {p[0]}" in line)
                    lines[at] = lines[at][:len(lines[at]) - len(lines[at].lstrip())] + patches[p]
                space = {}
                head = "" if text is methods[0] else "class Queue:\n"
                exec(head + "\n".join(lines), space)  # our own generated module, never model output
                cache[text, mine] = {k: v for k, v in vars(space["Queue"]).items() if callable(v)}
            members.update(cache[text, mine])
        return type("Queue", (), members)
    return build


def solve_x01c(text, slip=None, detail=None):
    source, patches, traces = parse(text)
    build = factory(source, patches)
    want = {t: play(lambda *a: Lease(*a, slip), v) for t, v in traces.items()}
    current = {t: play(build(()), v) for t, v in traces.items()}
    order = sorted(traces, key=lambda t: want[t] == current[t])

    def works(chosen):
        make = build(chosen)
        return all(play(make, traces[t]) == want[t] for t in order)

    slots, best = sorted({p[0] for p in patches}), []
    for size in range(len(slots) + 1):
        for group in combinations(slots, size):
            best += [c for c in product(*[[p for p in patches if p[0] == s] for s in group]) if works(c)]
        if best:
            break
    if slip is None:
        assert len(best) == 1, best
    if detail is not None:
        detail.update(needed_by={p: [t for t in traces if play(build(tuple(q for q in best[0] if q != p)), traces[t])
                                     != want[t]] for p in best[0]})
    return {"current": current, "required": want, "fix": list(best[0]) if best else []}


# --- X02c ---

TAIPEI = timezone(timedelta(hours=8))
STAMP = r"(\d{4}-\d\d-\d\d(?: \d\d:\d\d|T\d\d:\d\dZ))"


def instant(text, slip=None):
    if text.endswith("Z") and slip != "utc_read_as_local":
        return datetime.fromisoformat(text[:-1]).replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(text.rstrip("Z")).replace(tzinfo=TAIPEI)


def solve_x02c(text, slip=None, detail=None):
    at = lambda s: instant(s, slip)  # noqa: E731
    moments = dict(re.findall(rf'"(first|second)" is {STAMP}', text))
    outage = tuple(at("2026-12-09 " + t) for t in re.search(r"outage from 2026-12-09 (\d\d:\d\d) up to, but not including, (\d\d:\d\d)", text).groups())
    turns = {}                                   # role -> [(holder, start, end)]
    owns = {}
    for line in between(text, "Role holders:\n", "\n\nChanges").split("\n"):
        head, body = line.split(": ")
        role, _, checks = head.partition(" owns ")
        for check in checks.split(" and ") if checks else ["lead"]:
            owns[check] = role
        terms, start = [], None
        for part in re.split(r", then |; ", body):
            person = part.split(" ")[0]
            until, since = re.search(rf"until {STAMP}", part), re.search(rf"from {STAMP}", part)
            terms.append((person, at(since[1]) if since else start, at(until[1]) if until else None))
            start = terms[-1][2]
        turns[role] = terms
    changes = {}
    for line in between(text, "exclusive with):\n", "\n\nRecords").split("\n"):
        name, author, commit, when, checks, deps, rivals = [f.strip() for f in line.split("|")]
        split = lambda s: [] if s == "-" else s.split(",")  # noqa: E731
        changes[name] = dict(author=author, commit=commit, at=at(when), checks=split(checks), deps=split(deps), rivals=split(rivals))
    assert len({c["at"] for c in changes.values()}) == len(changes)
    records = []
    for line in between(text, "when it finished):\n", "\n\nReturn").split("\n"):
        rid, when, who, body = re.match(rf"(R\d\d) {STAMP} (\w+): (.+)$", line).groups()
        records.append((rid, at(when), who, body))
    assert slip or [r[1] for r in records] == sorted(r[1] for r in records)

    def held_role(person, check, when, now):
        when = now if slip == "role_now" else when
        return any(p == person and (a is None or a <= when) and (z is None or when < z) for p, a, z in turns[owns[check]])

    result, valid = {}, {}
    for label, moment in moments.items():
        now = at(moment)
        known = {r[0]: r for r in records if r[1] < now}
        void = set()
        for rid, when, who, body in sorted(known.values(), key=lambda r: r[0], reverse=True):
            hit = re.match(r"retraction of (R\d\d)$", body)
            if hit and rid not in void:              # later retractions are settled first
                target = known[hit[1]]
                assert slip or target[1] < when
                if who == target[2] or held_role(who, "lead", when, now) or slip == "anyone_retracts":
                    void.add(hit[1])
        if slip == "retraction_ignored":
            void = set()
        runs, waivers, blockers, closed = {}, {}, {}, set()
        valid[label] = []
        for rid, when, who, body in known.values():
            if rid in void:
                continue
            if hit := re.match(r"run (C\d+) (\w+) commit=(\w+) (pass|fail)$", body):
                if (hit[3] == changes[hit[1]]["commit"] or slip == "no_commit_check") and (
                        not outage[0] <= when < outage[1] or slip == "outage_missed"):
                    runs.setdefault((hit[1], hit[2]), []).append((when, hit[4] == "pass"))
            elif hit := re.match(rf"waiver (C\d+) (\w+) commit=(\w+) expires={STAMP}$", body):
                change = changes[hit[1]]
                if (hit[3] in ("any", change["commit"]) and now < at(hit[4]) and held_role(who, hit[2], when, now)
                        and (who != change["author"] or slip == "own_waiver")):
                    valid[label].append(rid)
                    waivers.setdefault((hit[1], hit[2]), set()).add(who)
            elif hit := re.match(r"blocker (B\d+) names (C\d+)$", body):
                blockers[hit[1]] = hit[2]
            elif hit := re.match(r"closing note for (B\d+)$", body):
                if hit[1] in blockers and (who != changes[blockers[hit[1]]]["author"] or slip == "author_closes"):
                    closed.add(hit[1])
            else:
                assert body.startswith("retraction of R"), body

        def satisfied(name, check):
            last = [ok for _, ok in sorted(runs.get((name, check), []))]
            need = 2 if check == "load" and slip != "load_once" else 1
            if len(last) >= need and all(last[-need:]):
                return True
            return len(waivers.get((name, check), ())) >= (2 if check == "security" else 1)

        verdict = {}
        for name in sorted(changes, key=(lambda n: int(n[1:])) if slip == "listed_order" else lambda n: changes[n]["at"]):
            change = changes[name]
            why = [c for c in change["checks"] if not satisfied(name, c)]
            why += sorted((b for b, n in blockers.items() if n == name and b not in closed), key=lambda b: int(b[1:]))
            why += [d for d in change["deps"] if verdict.get(d) != "ship"]
            why += ["exclusive" for r in change["rivals"] if verdict.get(r) == "ship"]
            verdict[name] = why[0] if why else "ship"
        result[label] = {n: verdict[n] for n in changes}
    if detail is not None:
        detail.update(order=sorted(changes, key=lambda n: changes[n]["at"]))
    return {**result, "valid_waivers": valid}


SLIPS2 = ("utc_read_as_local", "role_now", "anyone_retracts", "retraction_ignored", "no_commit_check", "outage_missed",
          "own_waiver", "author_closes", "load_once", "listed_order")


# --- X03c ---


def clock(second):
    return f"{second//3600:02}:{second//60%60:02}:{second % 60:02}"


def seconds(text):
    h, m, s = map(int, text.split(":"))
    return h * 3600 + m * 60 + s


SLIPS3 = ("clock_sign", "one_clock_per_node", "no_correction", "withdrawal_missed", "grant_unchanged", "refusals_missed",
          "waiting_missed", "renew_after_end")


def solve_x03c(text, slip=None, detail=None):
    log = between(text, "LOG\n", "\nEND OF LOG").split("\n")
    rows = [(int(n), seconds(t), node, body) for n, t, node, body in
            (re.match(r"#(\d+) (\S+) (\w+) +(.*)$", line).groups() for line in log)]
    # clock audits: node -> [(last record number it covers, local minus true)]
    offsets = {"kiln": [], "loom": [], "mast": []}
    for _, _, _, body in rows:
        if hit := re.match(r"clock audit: (\w+) (?:shows true time|runs (\d+) seconds (ahead of|behind) true time) in its records (?:from #\d+ )?(?:up to and including #(\d+)|to the end)$", body):
            shift = int(hit[2] or 0) * (-1 if hit[3] == "behind" else 1)
            offsets[hit[1]].append((int(hit[4] or 10 ** 6), shift))
    for spans in offsets.values():
        assert spans and spans[-1][0] == 10 ** 6 and spans == sorted(spans)

    def true_time(number, stamp, node):
        spans = offsets[node]
        off = spans[0][1] if slip == "one_clock_per_node" else next(o for last, o in spans if number <= last)
        return stamp + off if slip == "clock_sign" else stamp - off

    # record corrections: the latest ones are settled first, since a correction can itself be cancelled
    cancelled, changed = set(), {}
    for number, _, _, body in reversed(rows):
        if hit := re.match(r"record correction: in record #(\d+) read (\S+) instead of (\S+)$", body):
            if number not in cancelled and slip != "no_correction":
                assert slip or int(hit[1]) not in changed
                changed[int(hit[1])] = (hit[3], hit[2])
        elif hit := re.match(r"record correction: ignore record #(\d+)$", body):
            if number not in cancelled and slip != "withdrawal_missed":
                cancelled.add(int(hit[1]))
    grants, events = [(0, 60)], []
    for number, stamp, node, body in rows:
        if number in cancelled:
            continue
        if number in changed:
            old, new = changed[number]
            assert slip or len(re.findall(rf"(?<![\w-]){re.escape(old)}(?![\w-])", body)) == 1, (body, old)
            body = re.sub(rf"(?<![\w-]){re.escape(old)}(?![\w-])", new, body)
        if hit := re.match(r"config: from (\S+) true time, an acquire or renew on L-7 grants (\d+) seconds$", body):
            grants.append((seconds(hit[1]), int(hit[2])))
        if hit := re.match(r"lock L-7 (acquire|renew|release|write) token=(\d+)(?: item=(\w+))?$", body):
            events.append((true_time(number, stamp, node), hit[1], int(hit[2]), hit[3], node))
    assert slip or len({e[0] for e in events}) == len(events)
    events.sort(key=lambda e: e[0])
    grants.sort()

    def grant(at):
        return 60 if slip == "grant_unchanged" else [g for t, g in grants if t <= at][-1]

    holds, writes = {}, {}                       # token -> [start, end, node]
    live = lambda token, at: token in holds and holds[token][0] <= at < holds[token][1]  # noqa: E731
    refused = []
    for at, action, token, item, node in events:
        if action == "acquire":
            assert slip or token not in holds
            mine = any(live(t, at) and holds[t][2] == node for t in holds)
            higher = any(live(t, at) and t > token for t in holds)
            if (mine and slip != "refusals_missed") or (higher and slip != "waiting_missed"):
                refused.append(token)
            else:
                holds[token] = [at, at + grant(at), node]
        elif action == "write":
            writes[item] = live(token, at)
        elif live(token, at) or (slip == "renew_after_end" and token in holds and action == "renew"):
            holds[token][1] = at + grant(at) if action == "renew" else at
    edges = sorted({s for a, z, _ in holds.values() for s in (a, z)})
    double = sum(z - a for a, z in zip(edges, edges[1:]) if sum(h[0] <= a < h[1] for h in holds.values()) >= 2)
    if detail is not None:
        detail.update(changed=changed, cancelled=sorted(cancelled), events=[(clock(a), *rest) for a, *rest in events])
    return {"holds": [[t, clock(a), clock(z)] for t, (a, z, _) in sorted(holds.items())], "refused": sorted(refused),
            "double_held_seconds": double, "stale_writes": sorted(i for i, ok in writes.items() if not ok)}


# --- X04c ---

SLIPS4 = ("no_corrections", "withdrawals_missed", "order_kept", "halves_down", "cold_missed", "one_limit", "own_bench_counts", "refuse_nothing")
BENCHES = ("B1", "B2", "B3", "B4", "B5")


def solve_x04c(text, slip=None, detail=None):
    lots = {}
    for line in between(text, "bench, trays):\n", "\n\nBenches").split("\n"):
        name, crop, cells, bench, trays = line.split()
        lots[name] = dict(crop=crop, cells=int(cells), bench=bench, trays=int(trays))
    limits = {b: int(n) for b, n in re.findall(r"(B\d) (\d+)", between(text, "they hold: ", ". B5 is cold"))}
    if slip == "one_limit":
        limits = dict.fromkeys(BENCHES, 45)
    ops = [tuple(line.split(" ", 1)) for line in between(text, "Operations:\n", "\n\nCorrections").split("\n")]
    fixes = [tuple(line.split(" ", 1)) for line in between(text, "Corrections:\n", "\n\nReturn").split("\n")]
    withdrawn = set()
    for key, body in reversed(fixes):
        if (hit := re.match(r"(K\d) is withdrawn\.$", body)) and key not in withdrawn and slip != "withdrawals_missed":
            withdrawn.add(hit[1])
    for key, body in fixes:
        if key in withdrawn or slip == "no_corrections" or "withdrawn" in body:
            continue
        names = [n for n, _ in ops]
        if hit := re.match(r"(O\d\d) was typed wrong: (\w+) should be (\w+)\.$", body):
            at = names.index(hit[1])
            assert len(re.findall(rf"\b{hit[2]}\b", ops[at][1])) == 1, (key, ops[at])
            ops[at] = (hit[1], re.sub(rf"\b{hit[2]}\b", hit[3], ops[at][1]))
        elif hit := re.match(r"(O\d\d) really happened right after (O\d\d)\.$", body):
            if slip != "order_kept":
                moved = ops.pop(names.index(hit[1]))
                ops.insert([n for n, _ in ops].index(hit[2]) + 1, moved)
        else:
            hit = re.match(r"(O\d\d) never happened\.$", body)
            ops.pop(names.index(hit[1]))
    free = slip == "refuse_nothing"

    def total(bench, state=None):
        return sum(x["trays"] for x in (state or lots).values() if x["bench"] == bench)

    def place(words, lot):
        if words != "the emptiest bench":
            return words
        return min((b for b in BENCHES if b != lot["bench"] or slip == "own_bench_counts"), key=lambda b: (total(b), b))

    def apply(body):
        """The state after the operation, or None if a lot is missing or too small."""
        new = {k: dict(v) for k, v in lots.items()}
        body = re.sub(r"the largest (\w+) lot", lambda m: min(
            (k for k in lots if lots[k]["crop"] == m[1]), key=lambda k: (-lots[k]["trays"], k), default="L00"), body)
        fresh = re.search(r"new lot (L\d\d)", body)
        if any(x not in lots for x in re.findall(r"L\d\d", body) if not (fresh and x == fresh[1])):
            return None
        if hit := re.match(r"move (L\d\d) to (.+)$", body):
            new[hit[1]]["bench"] = place(hit[2], lots[hit[1]])
        elif hit := re.match(r"swap (L\d\d) and (L\d\d)$", body):
            new[hit[1]]["bench"], new[hit[2]]["bench"] = lots[hit[2]]["bench"], lots[hit[1]]["bench"]
        elif hit := re.match(r"split (half|\d+ trays) of (L\d\d) into new lot (L\d\d), placed on (.+)$", body):
            have = lots[hit[2]]["trays"]
            n = have // 2 if hit[1] == "half" else int(hit[1].split()[0])
            if not 0 < n < have:
                return None
            assert hit[3] not in lots
            new[hit[2]]["trays"] -= n
            new[hit[3]] = dict(lots[hit[2]], trays=n, bench=place(hit[4], lots[hit[2]]))
        elif hit := re.match(r"(?:sell|discard) (half|\d+ trays) of (L\d\d)$", body):
            have = lots[hit[2]]["trays"]
            n = (have + (slip != "halves_down")) // 2 if hit[1] == "half" else int(hit[1].split()[0])
            if n > have:
                return None
            new[hit[2]]["trays"] -= n
            if n == have:
                del new[hit[2]]
        else:
            hit = re.match(r"merge (L\d\d) into (L\d\d)$", body)
            one, two = lots[hit[1]], new[hit[2]]
            if (one["crop"], one["cells"]) != (two["crop"], two["cells"]) and not free:
                return None
            two["trays"] += one["trays"]
            del new[hit[1]]
        return new

    refused, trail, benches = [], [], {}
    for name, body in ops:
        new = apply(body)
        if new is not None and not free:
            over = any(total(b, new) > limits[b] and total(b, new) > total(b) for b in BENCHES)
            warm = any(x["bench"] == "B5" and x["crop"] in ("pepper", "tomato") for x in new.values())
            if over or (warm and slip != "cold_missed"):
                new = None
        trail.append(f"{name} {body}: " + ("refused" if new is None else "done"))
        if new is None:
            refused.append(name)
        else:
            lots = new
        benches[name] = {b: total(b) for b in BENCHES}
    if detail is not None:
        detail.update(trail=trail)
    return {"lots": {k: {"bench": v["bench"], "trays": v["trays"]} for k, v in sorted(lots.items())}, "refused": sorted(refused),
            "benches": {"O12": benches["O12"], "O24": benches["O24"], "end": {b: total(b) for b in BENCHES}},
            "total_cells": sum(v["trays"] * v["cells"] for v in lots.values())}


# --- X05c ---

TASKS = ("SM", "SN", "SP", "UM", "UN", "UP", "VM", "VN", "VP", "DM", "DP", "RX", "FT")
SLIPS5 = ("ignore_freshness", "ignore_absence", "ignore_link", "ignore_disk", "copy_during_upgrade")


def hhmm(text):
    h, m = map(int, text.split(":"))
    return h * 60 + m


def show(minute):
    return f"{minute // 60:02}:{minute % 60:02}"


def night(text, slip=None):
    """The original night as plain data."""
    minutes = {k: int(v) for k, v in re.findall(r"^([A-Z]{2}) (\d+) ", between(text, "what it does):\n", "\n\nLimits"), re.M)}
    assert tuple(minutes) == TASKS
    away = [hhmm(t) for t in re.search(r"operator is away from (\d\d:\d\d) to (\d\d:\d\d): no", text).groups()]
    fresh = int(re.search(r"only good for (\d+) minutes", text)[1])
    before = {(f"S{h}", f"U{h}") for h in "MNP"} | {(f"U{h}", f"V{h}") for h in "MNP"} | {("VM", "DM"), ("VP", "DP"), ("VN", "RX")}
    before |= {(t, "FT") for t in TASKS if t != "FT"}
    groups = {"down": {"UM", "UN", "UP"}, "link": {"SM", "SN", "SP", "DM", "DP"}, "operator": {"VM", "VN", "VP", "FT"},
              "disk": {"DM", "DP", "RX"}}
    apart = {("DM", "UM"), ("DM", "UN"), ("DP", "UN"), ("DP", "UP"), ("RX", "UN")}
    state = dict(minutes=minutes, away={t: [away] for t in groups["operator"]}, fresh=dict.fromkeys("MNP", fresh), before=before,
                 groups=groups, apart=apart, earliest=dict.fromkeys(TASKS, 60))
    if slip == "ignore_freshness":
        state["fresh"] = dict.fromkeys("MNP", 999)
    if slip == "ignore_absence":
        state["away"] = {}
    if slip == "ignore_link":
        groups["link"] = set()
    if slip == "ignore_disk":
        groups["disk"] = set()
    if slip == "copy_during_upgrade":
        state["apart"] = set()
    return state


def change(state, body):
    """Applies one changed condition, by its wording."""
    if hit := re.match(r"(\w\w) takes (\d+) minutes instead of (\d+)\.$", body):
        assert state["minutes"][hit[1]] == int(hit[3])
        state["minutes"][hit[1]] = int(hit[2])
    elif hit := re.match(r"The operator is away from (\S+) to (\S+) instead\.$", body):
        state["away"] = {t: [[hhmm(hit[1]), hhmm(hit[2])]] for t in state["away"]}
    elif body == "The storage link can carry two tasks at once, but not three.":
        state["groups"]["link"], state["pairs"] = set(), {"SM", "SN", "SP", "DM", "DP"}
    elif body == "Two hosts may be down at the same time, but M and N still may not.":
        state["groups"]["down"] = {"UM", "UN"}
    elif body == "RX loads another disk, so it may overlap DM and DP.":
        state["groups"]["disk"] = {"DM", "DP"}
    elif hit := re.match(r"Host (\w) has to be upgraded before host (\w): U\1 ends before U\2 starts; U\2 may start in the same minute in which U\1 ends\.$", body):
        state["before"].add((f"U{hit[1]}", f"U{hit[2]}"))
    elif hit := re.match(r"The snapshot of host (\w) is good for (\d+) minutes; the other two stay as they are\.$", body):
        state["fresh"][hit[1]] = int(hit[2])
    elif hit := re.match(r"Host (\w) may not go down before (\S+)\.$", body):
        state["earliest"][f"U{hit[1]}"] = hhmm(hit[2])
    else:
        raise AssertionError(body)


def table(state, finish):
    """Domains and pairwise allowed starts as bit masks over five-minute marks from 01:00."""
    long = {t: m // 5 for t, m in state["minutes"].items()}
    assert all(m % 5 == 0 for m in state["minutes"].values())
    size = (finish - 60) // 5
    domains = {}
    for t in TASKS:
        good = 0
        for s in range((state["earliest"][t] - 60) // 5, size - long[t] + 1):
            a, z = 60 + 5 * s, 60 + 5 * (s + long[t])
            if all(z <= x or a >= y for x, y in state["away"].get(t, ())):
                good |= 1 << s
        domains[t] = good
    full = (1 << size + 1) - 1
    allowed = {}

    def limit(one, two, test):
        """test(start of one, start of two); recorded in both directions."""
        for a, b, check in ((one, two, test), (two, one, lambda x, y: test(y, x))):
            masks = allowed.setdefault((a, b), [full] * (size + 1))
            for x in range(size + 1):
                masks[x] &= sum(1 << y for y in range(size + 1) if check(x, y))

    for a, b in state["before"]:
        limit(a, b, lambda x, y, n=long[a]: y >= x + n)
    clash = {tuple(sorted((a, b))) for g in state["groups"].values() for a in g for b in g if a < b}
    clash |= {tuple(sorted(p)) for p in state["apart"]}
    for a, b in clash:
        limit(a, b, lambda x, y, n=long[a], m=long[b]: y >= x + n or x >= y + m)
    for h, fresh in state["fresh"].items():
        limit(f"S{h}", f"U{h}", lambda x, y, n=long[f"S{h}"], f=fresh // 5: y <= x + n + f)
    return domains, allowed, long


def search(state, finish):
    """A schedule that ends by `finish`, or None. The search is exhaustive, so None is a proof."""
    domains, allowed, long = table(state, finish)
    near = {t: [b for a, b in allowed if a == t] for t in TASKS}
    pairs = state.get("pairs", set())

    def prune(domains, queue):
        while queue:
            a = queue.pop()
            for b in near[a]:
                reach, rest, masks = 0, domains[a], allowed[a, b]
                while rest:
                    low = rest & -rest
                    reach |= masks[low.bit_length() - 1]
                    rest ^= low
                cut = domains[b] & reach
                if cut != domains[b]:
                    if not cut:
                        return None
                    domains[b] = cut
                    queue.add(b)
        return domains

    def crowded(domains):
        """More than two fixed link tasks at once, where only two are allowed."""
        fixed = [(d.bit_length() - 1, long[t]) for t, d in domains.items() if t in pairs and d & (d - 1) == 0]
        return any(sum(s <= x < s + n for s, n in fixed) > 2 for x, _ in fixed)

    def go(domains):
        open_ = [t for t in TASKS if domains[t] & (domains[t] - 1)]
        if pairs and crowded(domains):
            return None
        if not open_:
            return {t: 60 + 5 * (domains[t].bit_length() - 1) for t in TASKS}
        # Branch on the order of two tasks that still can go both ways: cheaper than trying every start.
        t = min(open_, key=lambda x: bin(domains[x]).count("1"))
        count = bin(domains[t]).count("1")
        bits = [i for i in range(domains[t].bit_length()) if domains[t] >> i & 1]
        middle = bits[count // 2]
        low = domains[t] & ((1 << middle) - 1)
        for part in (low, domains[t] & ~low):
            after = prune({**domains, t: part}, {t})
            if after and (found := go(after)):
                return found
        return None

    start = prune(dict(domains), set(TASKS)) if all(domains.values()) else None
    return go(start) if start else None


def earliest(state):
    finish = 60 + sum(state["minutes"][t] for t in ("SN", "UN", "VN", "RX", "FT"))
    while not (found := search(state, finish)):
        finish += 5
    return finish, found


def solve_x05c(text, slip=None, detail=None):
    base, plan = earliest(night(text, slip))
    changed = {}
    for name, body in re.findall(r"^([A-F])\. (.+)$", between(text, "stays as above.\n", "\n\nReturn"), re.M):
        state = night(text, slip)
        change(state, body)
        changed[name] = show(earliest(state)[0])
    return {"base": show(base), "schedule": {t: show(plan[t]) for t in TASKS}, "changed": changed}


# --- X06c ---

SLIPS6 = ("trust_all_monitors", "flapping_trusted", "two_of_as_any", "single_fault", "or_as_and")


def graph(text, slip=None):
    """service -> list of (how many are needed, services)"""
    needs = {}
    for line in between(text, "gate, and one of search and report.\n", "\n\nRules").split("\n"):
        if hit := re.match(r"(.+) need nothing$", line):
            needs.update((s, []) for s in re.split(r", | and ", hit[1]))
            continue
        name, body = line.split(" needs ")
        if hit := re.match(r"two of (.+)$", body):
            needs[name] = [(1 if slip == "two_of_as_any" else 2, hit[1].split(", "))]
        else:
            needs[name] = [(len(p) if slip == "or_as_and" else 1, p) for p in (part.split(" or ") for part in body.split(", "))]
    assert all(s in needs for terms in needs.values() for _, group in terms for s in group)
    return needs


def fallen(needs, faults):
    down = set(faults)
    while True:
        more = {s for s, terms in needs.items() if s not in down
                and any(sum(x not in down for x in group) < n for n, group in terms)}
        if not more:
            return down
        down |= more


def solve_x06c(text, slip=None, detail=None):
    needs, answer, near = graph(text, slip), {}, {}
    sets = [(c, fallen(needs, c)) for size in range(5) for c in combinations(sorted(needs), size)]
    for name, body in re.findall(r"^(I\d): (.+)$", text, re.M):
        monitors = [(s, h, "!" in m, "~" in m) for s, h, m in re.findall(r"([\w-]+)@([\w-]+?)([!-]~?)(?= |$)", body)]
        assert len(monitors) == len(body.split()) and all(s in needs and h in needs for s, h, _, _ in monitors)

        def clashes(down):
            return sum(alert != (s in down) for s, h, alert, flap in monitors
                       if (not flap or slip == "flapping_trusted") and (h not in down or slip == "trust_all_monitors"))

        scored = [(clashes(down), len(c), c, down) for c, down in sets if slip != "single_fault" or len(c) < 2]
        least = min(x[:2] for x in scored)
        found = [x for x in scored if x[:2] == least]
        if slip is None:
            assert least[0] == 0 and len(found) == 1, (name, found)
        _, _, faults, down = found[0]
        near[name] = sum(x[0] <= 1 and x[1] <= len(faults) for x in scored) - 1
        answer[name] = {"faults": sorted(faults), "down": sorted(down),
                        "untrusted": sorted(s for s, h, _, flap in monitors if flap or h in down)}
    if detail is not None:
        detail.update(sets_with_at_most_one_contradiction=near)
    return answer


# --- X07c ---

SLIPS7 = ("no_guard", "guard_at_once", "links_not_followed", "links_follow_moves", "guard_on_named_path", "load_restores_guard",
          "swap_by_target", "failed_before_denied")


def solve_x07c(text, slip=None, detail=None):
    steps = re.findall(r"^(\d+) (.+)$", between(text, "Steps:\n", "\n\nReturn"), re.M)
    entries, loaded, pending, memory = {}, (), (), None
    reads = {}
    paths = [f"{d}/{n}" for d in ("plan", "live", "store") for n in "abc"]
    marks, trail = {"denied": [], "failed": [], "skipped": []}, []

    def reach(path):
        if slip == "links_not_followed":
            return path
        for _ in range(30):
            if entries.get(path, ("none",))[0] != "link":
                return path
            path = entries[path][1]
        raise AssertionError("link loop")

    def content(path):
        kind, value = entries.get(reach(path), ("none", None))
        return value if kind == "file" else None

    def guarded(*paths):
        return slip != "no_guard" and any(p == g or (g.endswith("/") and p.startswith(g)) for p in paths for g in loaded)

    def act(body):
        nonlocal loaded, pending, memory, entries
        if body == "restart":
            loaded = pending
        elif body == "save":
            memory = (dict(entries), loaded)
        elif body == "load":
            assert memory is not None
            entries = dict(memory[0])
            if slip == "load_restores_guard":
                loaded = memory[1]
        elif hit := re.match(r"set guard = (.+)$", body):
            pending = tuple(hit[1].split(", "))
            if slip == "guard_at_once":
                loaded = pending
        elif hit := re.match(r"(if|unless) (\S+) reads (\S+): (.+)$", body):
            return act(hit[4]) if (content(hit[2]) == hit[3]) == (hit[1] == "if") else "skipped"
        else:
            verb, one, sign, two = body.split(" ")
            assert (verb, sign) in {("write", "="), ("append", "+"), ("link", "->"), ("copy", "to"), ("move", "to"), ("swap", "and")}
            goal = {"write": one, "append": one, "copy": two}.get(verb)
            if goal:
                changes = (goal if slip == "guard_on_named_path" else reach(goal),)
            else:
                changes = (one,) if verb == "link" else (one, two)
            if verb == "swap" and slip == "swap_by_target":
                one, two = reach(one), reach(two)
            missing = {"write": False, "link": False, "append": content(one) is None, "copy": content(one) is None,
                       "move": one not in entries, "swap": one not in entries or two not in entries}[verb]
            order = [("denied", guarded(*changes)), ("failed", missing)]
            for label, true in reversed(order) if slip == "failed_before_denied" else order:
                if true:
                    return label
            if verb == "write":
                entries[reach(one)] = ("file", two)
            elif verb == "append":
                entries[reach(one)] = ("file", content(one) + "-" + two)
            elif verb == "link":
                entries[one] = ("link", two)
            elif verb == "copy":
                entries[reach(two)] = ("file", content(one))
            elif verb == "move":
                entries[two] = entries.pop(one)
                if slip == "links_follow_moves":
                    entries = {k: ("link", two) if v == ("link", one) else v for k, v in entries.items()}
            elif one != two:
                entries[one], entries[two] = entries[two], entries[one]
        return "done"

    for number, body in steps:
        result = act(body)
        trail.append(f"{number} {body}: {result}")
        if result != "done":
            marks[result].append(int(number))
        if number in ("10", "20", "30"):
            reads[number] = {p: content(p) for p in paths}
    if detail is not None:
        detail.update(trail=trail)
    return {"reads": reads, "files": {k: v for k, (kind, v) in sorted(entries.items()) if kind == "file"},
            "links": {k: v for k, (kind, v) in sorted(entries.items()) if kind == "link"}, **marks}


SLIPS_C = {1: ("boundary", "no_last_attempt", "rank_ignored", "no_ceiling", "flat_backoff"), 2: SLIPS2, 3: SLIPS3, 4: SLIPS4,
           5: SLIPS5, 6: SLIPS6, 7: SLIPS7}
SOLVERS_C = (solve_x01c, solve_x02c, solve_x03c, solve_x04c, solve_x05c, solve_x06c, solve_x07c)


def solve_c(number, text, slip=None, detail=None):
    return SOLVERS_C[number - 1](text, slip, detail)
