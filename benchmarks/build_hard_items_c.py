"""Variant c of X01-X07: clearly harder than a and b, and scored in many small parts.

The data below was picked offline from random candidates: tests/hard_item_solvers_c.py proves that each answer
is unique, and each usual mistake (SLIPS there) changes a part of the answer. All names are invented.
"""
import random


# --- X01c hardest-coding: a bigger queue module, two values per trace ---

TRACES_X01C = '''T1 (ttl=20, max_attempts=2, cap=1): submit(J1,k4,1,5); submit(J2,k4,1,5); claim(w1,15); submit(J3,k3,1,15); claim(w2,22); heartbeat(J3,w2,1,27); heartbeat(J3,w2,1,47); heartbeat(J1,w1,1,52); submit(J4,k3,1,72); submit(J5,k2,2,75); claim(w2,82); heartbeat(J5,w2,1,83); heartbeat(J5,w2,1,103); claim(w1,113); heartbeat(J3,w2,1,118)
T2 (ttl=30, max_attempts=3, cap=1): submit(J1,k3,3,3); submit(J2,k1,1,23); claim(w1,33); finish(J1,w1,1,True,36); finish(J1,w1,1,True,43); finish(J1,w1,1,False,44); submit(J3,k4,2,51); submit(J4,k2,3,51); claim(w1,52); heartbeat(J4,w1,1,82); submit(J5,k4,2,85); claim(w2,105); finish(J1,w1,1,True,125); heartbeat(J1,w1,1,135)
T3 (ttl=20, max_attempts=3, cap=1): submit(J1,k2,2,0); submit(J2,k1,1,7); submit(J3,k1,2,12); submit(J4,k3,1,24); claim(w1,39); finish(J1,w1,1,False,59); claim(w1,66); finish(J1,w1,2,False,71); finish(J1,w1,1,False,86); claim(w2,89); finish(J2,w2,1,False,96); claim(w1,106); heartbeat(J2,w2,1,106); claim(w1,121)
T4 (ttl=20, max_attempts=2, cap=1): submit(J1,k1,1,10); submit(J2,k2,3,10); claim(w2,17); claim(w1,20); finish(J2,w2,1,False,37); finish(J2,w2,1,False,38); heartbeat(J2,w2,1,48); heartbeat(J2,w2,1,51); claim(w1,54); submit(J3,k3,2,54); submit(J4,k4,1,55); claim(w1,60); submit(J5,k3,1,60); claim(w2,65); heartbeat(J3,w2,1,85)
T5 (ttl=30, max_attempts=3, cap=2): submit(J1,k3,2,12); submit(J2,k2,2,22); submit(J3,k1,2,32); claim(w2,32); claim(w2,47); heartbeat(J2,w2,1,67); submit(J4,k4,2,72); finish(J1,w2,1,True,75); heartbeat(J1,w2,1,75); submit(J5,k3,3,75); claim(w2,87); finish(J1,w2,2,False,117); finish(J1,w2,1,False,132); claim(w1,152); heartbeat(J1,w1,3,172); heartbeat(J1,w1,3,192)
T6 (ttl=30, max_attempts=2, cap=1): submit(J1,k2,2,0); submit(J2,k4,1,12); submit(J3,k3,2,17); claim(w1,27); claim(w2,32); claim(w1,39); heartbeat(J1,w1,1,57); heartbeat(J3,w2,1,57); submit(J4,k4,2,62); heartbeat(J3,w2,1,63); heartbeat(J3,w2,1,63); submit(J5,k3,3,75); claim(w1,90); heartbeat(J3,w2,1,95)
T7 (ttl=30, max_attempts=3, cap=2): submit(J1,k3,1,15); submit(J2,k1,1,30); claim(w1,40); finish(J1,w1,1,True,41); claim(w2,42); submit(J3,k4,2,57); heartbeat(J1,w1,1,77); submit(J4,k2,3,84); submit(J5,k1,1,96); claim(w1,99); claim(w1,104); finish(J4,w1,1,True,129); claim(w1,129); claim(w1,130); claim(w1,140)
T8 (ttl=20, max_attempts=2, cap=1): submit(J1,k1,1,1); submit(J2,k4,2,6); claim(w2,26); finish(J2,w2,1,True,26); submit(J3,k2,1,29); submit(J4,k2,3,29); submit(J5,k2,3,49); finish(J2,w2,1,False,69); heartbeat(J2,w2,1,84); claim(w1,84); heartbeat(J1,w1,1,104); claim(w2,107); heartbeat(J1,w2,1,127); heartbeat(J2,w2,1,142); heartbeat(J1,w2,2,142)
T9 (ttl=20, max_attempts=2, cap=2): submit(J1,k4,1,12); submit(J2,k2,1,13); claim(w1,33); finish(J1,w1,1,True,53); claim(w2,56); finish(J1,w2,2,True,66); submit(J3,k3,3,69); heartbeat(J1,w2,2,74); submit(J4,k4,1,77); submit(J5,k2,1,84); claim(w1,84); heartbeat(J3,w1,1,96); finish(J3,w1,1,True,116); claim(w1,131)'''

QUEUE_X01C = '''class Queue:
    def __init__(self, ttl, max_attempts, cap):
        self.ttl, self.max_attempts, self.cap, self.jobs = ttl, max_attempts, cap, {}

    def submit(self, job_id, key, rank, now):
        for other in self.jobs.values():
            if other["key"] == key and other["state"] != "failed":  # slot A
                return other["id"]
        self.jobs[job_id] = dict(id=job_id, key=key, rank=rank, state="queued", attempt=0,
                                 owner=None, start=0, expires=0, ready=now)
        return job_id

    def claim(self, worker, now):
        for job in self.jobs.values():
            if job["state"] == "running" and job["expires"] < now:  # slot B
                job["state"] = "queued"  # slot C
        if sum(j["owner"] == worker for j in self.jobs.values()) >= self.cap:  # slot D
            return None
        waiting = [j for j in self.jobs.values() if j["state"] == "queued" and j["ready"] <= now]
        if not waiting:
            return None
        job = min(waiting, key=lambda j: (j["ready"], j["rank"]))  # slot E
        job.update(state="running", owner=worker, attempt=job["attempt"] + 1, start=now, expires=now + self.ttl)
        return job["id"]

    def heartbeat(self, job_id, worker, attempt, now):
        job = self.jobs[job_id]
        if job["owner"] != worker:  # slot F
            return False
        job["expires"] = now + self.ttl  # slot G
        return True

    def finish(self, job_id, worker, attempt, ok, now):
        job = self.jobs[job_id]
        if job["owner"] != worker:  # slot H
            return "stale"
        if ok:
            job["state"] = "done"
        elif job["attempt"] < self.max_attempts:
            job.update(state="queued", ready=now + 10)  # slot I
        else:
            job["state"] = "failed"
        return job["state"]

    def show(self):
        return " ".join(f'{j["id"]}={j["state"]}#{j["attempt"]}@{j["expires"]}' for j in self.jobs.values())'''

REPLACEMENTS_X01C = '''A1  if other["key"] == key and other["state"] in ("queued", "running"):
A2  if other["key"] == key:
B1  if job["state"] == "running" and job["expires"] <= now:
C1  job["state"] = "queued" if job["attempt"] < self.max_attempts else "failed"
C2  job["state"] = "queued" if job["attempt"] <= self.max_attempts else "failed"
C3  job.update(state="queued" if job["attempt"] < self.max_attempts else "failed", ready=job["expires"])
D1  if sum(j["owner"] == worker and j["state"] == "running" for j in self.jobs.values()) >= self.cap:
D2  if sum(j["owner"] == worker and j["state"] != "done" for j in self.jobs.values()) >= self.cap:
E1  job = min(waiting, key=lambda j: (-j["rank"], j["ready"]))
E2  job = min(waiting, key=lambda j: (j["rank"], j["ready"]))
E3  job = min(waiting, key=lambda j: (j["ready"], -j["rank"]))
F1  if job["owner"] != worker or job["state"] != "running":
F2  if job["attempt"] != attempt or job["state"] != "running" or now > job["expires"]:
F3  if job["attempt"] != attempt or job["state"] != "running" or now >= job["expires"]:
G1  job["expires"] = min(now + self.ttl, job["start"] + 2 * self.ttl)
G2  job["expires"] = min(job["expires"] + self.ttl, job["start"] + 2 * self.ttl)
H1  if job["owner"] != worker or job["state"] != "running":
H2  if job["attempt"] != attempt or job["state"] != "running":
H3  if job["attempt"] != attempt or job["state"] != "running" or now >= job["expires"]:
I1  job.update(state="queued", ready=now + 10 * job["attempt"])
I2  job.update(state="queued", ready=now + 10 * (self.max_attempts - job["attempt"]))'''


def x01c(traces):
    return f"""This Python module hands jobs to workers under a lease.

{QUEUE_X01C}

Contract the module must meet:
R1. submit with a key that belongs to a queued, running or done job returns that job's id and creates nothing. If every job with that key has failed, a new job is created.
R2. A lease granted or renewed until time e is over at e: from now = e onwards it is expired. In the stored state the job stays running until the next claim call.
R3. Every claim call, and no other call, first settles all expired jobs, for every worker. An expired job that has had max_attempts attempts becomes failed. Any other expired job is queued again and keeps its old ready time.
R4. A worker that holds cap running jobs, counted after the settling of R3, gets None. Finished, failed and queued jobs do not count.
R5. Otherwise claim hands out, among the queued jobs with ready <= now, the one with the highest rank (the largest number); on equal rank the one with the earliest ready time; if that is equal too, the one submitted first. If there is none it returns None.
R6. heartbeat and finish take effect only for the current attempt of a running job whose lease has not expired at that moment. Otherwise heartbeat returns False, finish returns "stale", and nothing changes.
R7. A heartbeat at time t moves the end of the lease to t+ttl, but never past the time of the claim plus 2*ttl.
R8. After finish(ok=False) with attempts left, the job is ready again 10 seconds times the number of the attempt that failed, counted from the finish call.

Each candidate replaces the whole line marked with its slot letter. At most one candidate per slot.
{REPLACEMENTS_X01C}

Traces, each on a new Queue. The value of a trace is the string that show() returns after the last call.
{traces}

Answer three questions.
1. current: the value of every trace with the module exactly as printed.
2. required: the value of every trace for a module that meets the whole contract. Everything that the rules do not name stays as the printed code writes it, also old expires values.
3. fix: the smallest set of candidates that gives every trace its required value. Do not add a candidate that no trace needs, even if the contract would.
Shape: {{"current": {{"T1": "J1=done#1@30 J2=...", ...}}, "required": {{"T1": "...", ...}}, "fix": ["A1", ...]}}."""


# --- X02c hard-judgment: the same evidence at two decision moments ---

CHANGES_X02C = '''C1 | fir | 4b8 | 2026-12-09T03:59Z | unit,security | C4 | C10
C2 | birch | 6e1 | 2026-12-09 11:17 | unit,load | C6 | -
C3 | birch | 7c2 | 2026-12-09T05:44Z | unit,canary | C8 | C12
C4 | elm | 8a1 | 2026-12-08T13:17Z | unit,e2e | - | -
C5 | cedar | 6f6 | 2026-12-09 21:05 | unit,e2e,security | C7 | -
C6 | birch | 6e3 | 2026-12-09T02:21Z | unit,e2e | C8 | C10
C7 | ash | 5b6 | 2026-12-08T22:02Z | unit | C8 | -
C8 | doum | 8e3 | 2026-12-08 22:20 | unit,e2e | C4 | -
C9 | elm | 4f7 | 2026-12-09 17:14 | unit,load | C10 | -
C10 | birch | 6f3 | 2026-12-08 23:23 | unit | C8 | C1,C6,C11
C11 | fir | 6b6 | 2026-12-09 15:57 | unit | C1,C6 | C10
C12 | doum | 5f8 | 2026-12-09T00:29Z | unit,canary | C4 | C3'''

RECORDS_X02C = '''R01 2026-12-09 01:01 ci: run C4 e2e commit=8a1 fail
R02 2026-12-09 03:19 ci: run C4 unit commit=8a1 pass
R03 2026-12-09 04:01 ci: run C8 e2e commit=8e3 fail
R04 2026-12-09 05:14 ci: run C4 e2e commit=8a1 pass
R05 2026-12-08T23:00Z birch: waiver C7 unit commit=5b6 expires=2026-12-10 11:30
R06 2026-12-09 09:47 ci: run C8 unit commit=8e3 pass
R07 2026-12-09 11:49 ci: run C2 load commit=6e1 pass
R08 2026-12-09 12:10 ash: waiver C1 unit commit=4b8 expires=2026-12-13 00:00
R09 2026-12-09 12:15 ash: waiver C6 unit commit=6e3 expires=2026-12-12 09:00
R10 2026-12-09 13:22 ci: run C10 unit commit=6f3 pass
R11 2026-12-09 13:28 fir: blocker B1 names C4
R12 2026-12-09 14:02 ci: run C2 unit commit=6e1 fail
R13 2026-12-09 14:17 ci: run C4 e2e commit=8a1 fail
R14 2026-12-09 14:18 ci: run C12 unit commit=5f8 fail
R15 2026-12-09T06:30Z ci: run C8 e2e commit=8e3 pass
R16 2026-12-09 14:37 ci: run C6 e2e commit=6e3 fail
R17 2026-12-09 14:44 ci: run C6 unit commit=6e3 fail
R18 2026-12-09 15:16 ci: run C1 security commit=4b8 fail
R19 2026-12-09T08:08Z ash: waiver C11 unit commit=any expires=2026-12-11T00:00Z
R20 2026-12-09 16:29 ci: run C11 unit commit=6b6 fail
R21 2026-12-09 17:25 birch: waiver C9 unit commit=any expires=2026-12-13 00:00
R22 2026-12-09 17:48 ci: run C1 unit commit=4b8 fail
R23 2026-12-09T11:21Z doum: closing note for B1
R24 2026-12-09 19:27 hazel: retraction of R04
R25 2026-12-09 19:52 ci: run C6 e2e commit=8c3 pass
R26 2026-12-09 20:35 ci: run C3 unit commit=7c2 pass
R27 2026-12-09T12:58Z ci: run C6 unit commit=6e3 pass
R28 2026-12-09 21:16 birch: waiver C5 unit commit=any expires=2026-12-13 00:00
R29 2026-12-09 21:20 ci: run C5 e2e commit=6f6 fail
R30 2026-12-09 21:32 gale: retraction of R21
R31 2026-12-09 22:45 ci: run C3 canary commit=7c2 pass
R32 2026-12-09 22:49 ci: run C2 unit commit=6e1 pass
R33 2026-12-09 23:54 ci: run C2 load commit=6e1 pass
R34 2026-12-10 01:08 ci: run C5 security commit=6f6 fail
R35 2026-12-10 03:03 ci: run C7 unit commit=5b6 pass
R36 2026-12-10 04:39 hazel: retraction of R21
R37 2026-12-10 05:00 fir: waiver C5 security commit=6f6 expires=2026-12-12T01:00Z
R38 2026-12-10 07:00 birch: waiver C12 unit commit=5f8 expires=2026-12-11 08:00
R39 2026-12-10 07:15 fir: waiver C1 security commit=any expires=2026-12-11 12:30
R40 2026-12-10T00:00Z elm: waiver C5 security commit=any expires=2026-12-10 11:30
R41 2026-12-10 08:15 doum: waiver C9 load commit=any expires=2026-12-11 12:30
R42 2026-12-10 08:16 cedar: waiver C12 canary commit=5f8 expires=2026-12-11 12:30
R43 2026-12-10 08:30 elm: waiver C1 security commit=4b8 expires=2026-12-13 00:00
R44 2026-12-10 09:25 ci: run C5 e2e commit=6f6 pass
R45 2026-12-10 09:35 ash: waiver C5 e2e commit=6f6 expires=2026-12-11 08:00
R46 2026-12-10T02:56Z ci: run C12 canary commit=5f8 pass
R47 2026-12-10T04:23Z gale: retraction of R43
R48 2026-12-10 14:36 ci: run C10 unit commit=6f3 pass
R49 2026-12-10 15:53 ci: run C11 unit commit=6b6 pass
R50 2026-12-10 17:17 ci: run C2 unit commit=6e1 pass
R51 2026-12-11 00:10 gale: retraction of R49
R52 2026-12-11 02:59 ci: run C5 unit commit=6f6 pass
R53 2026-12-11T04:34Z gale: retraction of R51'''


def x02c(changes, records):
    return f"""Decide which changes ship, at two moments: "first" is 2026-12-10 12:00 and "second" is 2026-12-11 12:00. Each decision is made from scratch, from the records written before that moment; the second one does not look at the first. Times ending in Z are UTC, all others are +08:00.

Rules:
G1. Changes are decided one after another in the order of their commit times, earliest first. A change is held for the first problem found in this order: a required check that is not satisfied (in the order listed), an open blocker that names it (lowest number first), a change it depends on that has not already been decided to ship (in the order listed; one whose turn comes later has not been decided yet), a change it is exclusive with that has already been decided to ship.
G2. A run counts only for the exact commit it ran on, and not at all if it finished during the runner outage from 2026-12-09 13:00 up to, but not including, 14:30. For the final commit of a change, the counting run that finished last decides, pass or fail. The load check is stricter: the last two counting runs must both have passed.
G3. A required check that its runs do not satisfy is satisfied by a valid waiver instead. A waiver is valid only if all of this holds: it names that check; its commit is the final commit of the change, or it says commit=any; it has not expired at the decision moment; its signer held the role that owns the check at the moment of signing; and its signer is not the author of the change.
G4. The security check needs two valid waivers from two different people instead of one.
G5. A blocker is open from the moment it is written until someone who is not the author of the named change writes a closing note.
G6. A retraction makes the named record count as never written. It works only if it was written by the person who wrote that record, or by the person who was release lead when the retraction was written. A retraction is itself a record and can be retracted in the same way.

Role holders:
qa owns unit and e2e: ash until 2026-12-09 12:00, then birch until 2026-12-10 09:00, then ash again
ops owns canary and load: cedar until 2026-12-10 08:00, then doum
security owns security: elm the whole time; fir from 2026-12-10 07:00
release lead: gale until 2026-12-10 18:00, then hazel

Changes (id | author | final commit | commit time | required checks | depends on | exclusive with):
{changes}

Records (id, time written, writer, content; for a run the time is when it finished):
{records}

Return for each moment every change with "ship" or the reason that holds it: the name of the check, the id of the blocker, the id of the change it depends on, or "exclusive". Also return for each moment every waiver record that is valid under G3 at that moment, whether or not it changes the outcome. A retracted waiver is not valid.
Shape: {{"first": {{"C1": "ship", "C2": "unit", ...}}, "second": {{"C1": "ship", ...}}, "valid_waivers": {{"first": ["R05", ...], "second": [...]}}}}."""


# --- X03c long-context: lease history with clocks that change ---

SEED_X03C = 880


def hms(second):
    return f"{second//3600:02}:{second//60%60:02}:{second % 60:02}"


def x03c_log():
    """Signals are authored in true time, then written in the clock the node had at that point of the log."""
    rng = random.Random(SEED_X03C)
    base, events = 3 * 3600, []                  # (true second, node, text, tag)
    taken = set()

    def put(true, node, text, tag=None):
        while text.startswith("lock L-7") and true in taken:
            true += 1
        taken.add(true)
        events.append((true, node, text, tag))
        return true

    at, item, wrong = base + 90, 0, []
    tokens = list(range(41, 61))
    for i in range(0, 19, 2):                    # some nodes come late with an old token
        if rng.random() < .4:
            tokens[i], tokens[i + 1] = tokens[i + 1], tokens[i]
    for token in tokens:
        node, now = rng.choice(("kiln", "loom", "mast")), at
        put(now, node, f"lock L-7 acquire token={token}")
        for _ in range(rng.choice((0, 1, 2, 2, 3))):
            now += rng.choice((25, 38, 47, 55, 58, 61, 66, 72, 85, 93))
            put(now, node, f"lock L-7 renew token={token}", f"renew{token}" if f"renew{token}" not in wrong else None)
            wrong.append(f"renew{token}")
            if rng.random() < .55:
                item += 1
                put(now + rng.choice((12, 30, 44, 57, 63, 80, 88, 95)), rng.choice((node, node, "kiln", "mast")),
                    f"lock L-7 write token={token} item=W{item:02}")
        if rng.random() < .3:
            put(now + rng.choice((15, 33, 52)), node, f"lock L-7 release token={token}", f"release{token}")
        elif rng.random() < .5:
            item += 1
            put(now + rng.choice((40, 57, 62, 88)), node, f"lock L-7 write token={token} item=W{item:02}")
        if rng.random() < .4:                    # look-alikes on other locks reuse the token number
            other = rng.choice(("L-17", "L-70"))
            put(at + rng.randrange(5, 60), rng.choice(("kiln", "loom", "mast")), f"lock {other} acquire token={token}")
            put(at + rng.randrange(60, 90), rng.choice(("kiln", "loom", "mast")), f"lock {other} renew token={token}", f"other{token}")
        at += rng.choice((35, 58, 70, 95, 110, 130, 150))
    end = max(at, max(e[0] for e in events)) + 60
    put(base + 700, "kiln", "config: from 03:12:00 true time, an acquire or renew on L-7 grants 90 seconds", "grant1")
    put(base + 1500, "mast", "config: from 03:23:00 true time, an acquire or renew on L-7 grants 50 seconds", "grant2")
    tagged = [e[3] for e in events if e[3]]
    renews = rng.sample([t for t in tagged if t.startswith("renew")], 3)
    other = rng.choice([t for t in tagged if t.startswith("other")])
    gone = rng.choice([t for t in tagged if t.startswith("release")])
    put(end + 10, "kiln", "record correction: in record {%s} read L-17 instead of L-7" % renews[0], "k1")
    put(end + 20, "kiln", "record correction: in record {grant2} read 03:26:00 instead of 03:23:00", "k2")
    put(end + 30, "loom", "record correction: in record {%s} read L-70 instead of L-7" % renews[1], "k3")
    put(end + 40, "kiln", "record correction: in record {%s} read L-7 instead of %s" % (
        other, next(e[2].split()[1] for e in events if e[3] == other)), "k4")
    put(end + 50, "mast", "record correction: ignore record {%s}" % gone, "k5")
    put(end + 60, "kiln", "record correction: ignore record {k3}", "k6")
    put(end + 70, "loom", "record correction: ignore record {k1}", "k7")
    put(end + 80, "kiln", "record correction: ignore record {k7}", "k8")
    # True second from which a clock runs differently: node -> [(from, local minus true)]
    skew = {"kiln": [(0, 0), (base + 1300, -48)], "loom": [(0, 95), (base + 840, -37), (base + 1680, 0)],
            "mast": [(0, -140), (base + 1080, 62)]}
    noise = ("cache sweep done, {n} entries kept", "probe ok in {n} ms", "queue depth {n}, no action",
             "lock L-9 renew token={n}", "backup chunk {n} stored", "retry budget {n} left, not used",
             "lock service answered in {n} ms", "worker {n} idle", "lease table snapshot {n} written, no change")
    for _ in range(700):
        put(base + rng.randrange(0, end - base), rng.choice(tuple(skew)), rng.choice(noise).format(n=rng.randrange(3, 980)))
    # Arrival order at the collector: near the true order, but not equal to it.
    events.sort(key=lambda e: (e[0] + (rng.randrange(-25, 26) if e[0] < end else 0), e[1], e[2]))
    ids, audits = {}, []
    for i, (_, _, _, tag) in enumerate(events, 1001):
        if tag:
            ids[tag] = f"#{i:04}"
    lasts = {}
    for node, spans in skew.items():
        for n, (begin, off) in enumerate(spans):
            until = spans[n + 1][0] if n + 1 < len(spans) else None
            last = max(i for i, e in enumerate(events, 1001) if e[1] == node and (until is None or e[0] < until))
            first = max([x for x, _ in lasts.get(node, [])], default=None)
            lasts.setdefault(node, []).append((last if until else 10 ** 6, off))
            say = "shows true time" if not off else f"runs {abs(off)} seconds {'ahead of' if off > 0 else 'behind'} true time"
            start = f" from #{first + 1:04}" if first else ""
            audits.append(f"clock audit: {node} {say} in its records{start} " + (f"up to and including #{last:04}" if until else "to the end"))
    order = [2, 0, 5, 3, 1, 6, 4]
    events += [(end + 100 + 10 * i, "kiln", audits[k], None) for i, k in enumerate(order)]
    lines = []
    for i, (true, node, text, _) in enumerate(events, 1001):
        for tag, number in ids.items():
            text = text.replace("{" + tag + "}", number)
        lines.append(f"#{i:04} {hms(true + next(off for last, off in lasts[node] if i <= last))} {node:<4} {text}")
    return ("\n".join(lines) + "\n").encode()


def x03c():
    return """Reconstruct the real history of lock L-7 from the log below, in true time.

How to read the log:
- Each line is: record number, the writing node's own clock, node, text. Lines are in arrival order, which is not event order.
- Clock audits at the end say how each node's clock differs from true time, for which stretch of its records. A stretch is given by record numbers.
- A record correction changes how one earlier record is to be read, or says that a record is to be ignored. An ignored record counts as never written; if it was a correction itself, what it said no longer applies.
- Only lock L-7 matters. Other locks reuse the same token numbers.

How the lock works:
- acquire asks for a hold for its token, for the node that writes the record. It is refused, and that token never gets a hold, if at that moment the same node has an active hold on L-7, or if a hold with a higher token number is active. Otherwise the hold starts, even while other holds are active, and does not end them.
- A hold ends at its release, or when the granted time since its last acquire or renew runs out, whichever comes first. The grant is 60 seconds unless the log says otherwise.
- Any node may renew or release a token, not only the node that acquired it. A renew or release for a token without an active hold does nothing. At the exact end second the hold is already over.
- A write is stale if its token's hold is not active at the true time of the write, whichever node writes it.

Return:
- holds: every hold on L-7 as [token, true start, true end], times as HH:MM:SS.
- refused: the tokens whose acquire was refused.
- double_held_seconds: total number of seconds in which two or more holds were active.
- stale_writes: the item ids of all stale writes on L-7.
Shape: {"holds": [[41, "HH:MM:SS", "HH:MM:SS"], ...], "refused": [42, ...], "double_held_seconds": 0, "stale_writes": ["W01", ...]}.

LOG
{{fixture:x03c.log}}
END OF LOG"""


# --- X04c bulk-mechanical: ledger with targets that depend on the state ---

LOTS_X04C = '''L01 cabbage 128 B5 19
L02 cabbage 128 B4 18
L03 cabbage 72 B4 19
L04 broccoli 128 B2 13
L05 broccoli 128 B5 10
L06 broccoli 72 B1 22
L07 pepper 72 B3 9
L08 pepper 72 B3 16
L09 pepper 128 B1 15
L10 tomato 128 B2 21
L11 tomato 128 B4 17
L12 lettuce 200 B2 11'''

OPS_X04C = '''O01 sell 2 trays of L02
O02 move the largest pepper lot to the emptiest bench
O03 swap L06 and L11
O04 discard 4 trays of L08
O05 move the largest cabbage lot to B4
O06 discard 4 trays of the largest cabbage lot
O07 sell half of the largest tomato lot
O08 discard 2 trays of L01
O09 merge L09 into L08
O10 split half of L06 into new lot L13, placed on B3
O11 merge L03 into L02
O12 swap L11 and L07
O13 move L07 to B4
O14 move L09 to B1
O15 split half of L10 into new lot L14, placed on B4
O16 split 4 trays of L09 into new lot L15, placed on the emptiest bench
O17 sell 6 trays of the largest tomato lot
O18 move the largest cabbage lot to the emptiest bench
O19 sell 12 trays of the largest pepper lot
O20 split half of L10 into new lot L16, placed on B5
O21 sell 6 trays of L04
O22 move the largest pepper lot to B5
O23 split half of L13 into new lot L17, placed on B2
O24 sell half of L17
O25 move the largest pepper lot to the emptiest bench
O26 split 9 trays of L13 into new lot L18, placed on B2
O27 swap L18 and L11
O28 merge L15 into L09
O29 split half of L16 into new lot L19, placed on B5
O30 sell half of L03
O31 move L17 to the emptiest bench
O32 move the largest broccoli lot to the emptiest bench
O33 swap L04 and L09
O34 merge L05 into L04'''

CORRECTIONS_X04C = '''K1 O22 was typed wrong: B5 should be B1.
K2 O07 really happened right after O29.
K3 O01 was typed wrong: 2 should be 7.
K4 O17 never happened.
K5 K3 is withdrawn.
K6 O05 was typed wrong: B4 should be B5.
K7 K1 is withdrawn.
K8 K7 is withdrawn.
K9 O23 was typed wrong: B2 should be B5.'''


def x04c(lots, ops, corrections):
    return f"""Bring this nursery tray ledger up to date.

Starting lots (lot, crop, cells per tray, bench, trays):
{lots}

Benches and the most trays they hold: B1 45, B2 50, B3 40, B4 60, B5 35. B5 is cold: no pepper and no tomato may be put there.

Rules:
1. Apply the operations in order. An operation is refused as a whole, and changes nothing, if it breaks any rule below. Later operations then see the unchanged state.
2. No bench may hold more than its limit after an operation, and no pepper or tomato may arrive on B5. Only the state after the whole operation counts. A move to the bench where the lot already is succeeds and changes nothing.
3. A merge puts all trays of the first lot into the second lot, on the second lot's bench, and the first lot stops existing. It is refused if the crops differ or if the cells per tray differ.
4. An operation is refused if it names a lot that does not exist at that point; the new lot that a split itself creates is exempt. It is also refused if it takes more trays than the lot has, or splits off all of its trays. A lot that reaches 0 trays by sale or discard stops existing.
5. "Half" means half of the trays the lot has at that point, rounded up for a sale and rounded down for a split.
6. "The emptiest bench" is the bench with the fewest trays at that point, not counting the bench the lot stands on; on a tie the lowest bench number. It is chosen by tray count alone, before any other rule is looked at.
7. "The largest lot" of a crop is the lot of that crop with the most trays at that point, whatever its cells per tray; on a tie the lowest lot number.
8. "Swap" exchanges the benches of two lots.
9. The corrections below were found afterwards. The ledger must read as if the operations had been written correctly from the start, so everything after a corrected operation has to be worked out again. An operation that never happened is not a refused operation. A withdrawn correction counts as never written. If one correction withdraws another and is withdrawn itself, the first one stands.

Operations:
{ops}

Corrections:
{corrections}

Return
- lots: the final lots with bench and trays. Leave out lots that no longer exist.
- refused: the refused operations.
- benches: the trays on every bench right after O12, right after O24 and at the end.
- total_cells: the number of cells in all remaining trays.
Shape: {{"lots": {{"L01": {{"bench": "B1", "trays": 0}}, ...}}, "refused": ["O01", ...], "benches": {{"O12": {{"B1": 0, "B2": 0, "B3": 0, "B4": 0, "B5": 0}}, "O24": {{...}}, "end": {{...}}}}, "total_cells": 0}}."""


# --- X05c consult: one night and six changed conditions ---

MINUTES_X05C = dict(SM=25, SN=25, SP=15, UM=30, UN=30, UP=35, VM=10, VN=20, VP=20, DM=40, DP=20, RX=50, FT=20)
AWAY_X05C, FRESH_X05C = ('02:10', '02:45'), 10

CHANGES_X05C = '''A. Two hosts may be down at the same time, but M and N still may not.
B. Host N may not go down before 02:55.
C. Host N has to be upgraded before host M: UN ends before UM starts; UM may start in the same minute in which UN ends.
D. RX loads another disk, so it may overlap DM and DP.
E. RX takes 35 minutes instead of 50.
F. The operator is away from 03:05 to 03:50 instead.'''


def x05c(minutes, away, fresh, changes):
    m = minutes
    return f"""Three hosts, M, N and P, need maintenance tonight. Nothing starts before 01:00. Find the earliest possible finish of the whole night, and the earliest possible finish again under each of six changed conditions.

Tasks (id, minutes, what it does):
SM {m['SM']} snapshot of host M
SN {m['SN']} snapshot of host N
SP {m['SP']} snapshot of host P
UM {m['UM']} upgrade of host M; M is down for the whole task
UN {m['UN']} upgrade of host N; N is down for the whole task
UP {m['UP']} upgrade of host P; P is down for the whole task
VM {m['VM']} check of host M, done by the operator
VN {m['VN']} check of host N, done by the operator
VP {m['VP']} check of host P, done by the operator
DM {m['DM']} data copy between M and N
DP {m['DP']} data copy between N and P
RX {m['RX']} index rebuild on host N
FT {m['FT']} failover test, done by the operator, uses all three hosts

Limits:
L1. Each upgrade starts after the snapshot of the same host has ended, and each check starts after the upgrade of the same host has ended.
L2. A snapshot is only good for {fresh} minutes: an upgrade must start no later than {fresh} minutes after the snapshot of its host ends.
L3. No two hosts are down at the same time.
L4. SM, SN, SP, DM and DP all use the one storage link, so no two of them overlap.
L5. There is one operator. Operator tasks do not overlap, and the operator is away from {away[0]} to {away[1]}: no operator task may overlap that period.
L6. DM starts after VM has ended, and DP after VP has ended. Each copy needs both of its hosts up for its whole length.
L7. RX starts after VN has ended, and needs host N up.
L8. FT starts after all other tasks have ended.
L9. DM, DP and RX all load the disk of host N, so no two of them overlap.
A task may start in the same minute in which another ends. Everything else may run in parallel. All starts are on five-minute marks.

Changed conditions. Each one is applied alone to the original night; everything it does not mention stays as above.
{changes}

Return
- base: the earliest finish of the original night as HH:MM, meaning the end of FT.
- schedule: one complete schedule for the original night that reaches it (start times).
- changed: the earliest finish under each changed condition.
Shape: {{"base": "HH:MM", "schedule": {{"SM": "HH:MM", ...}}, "changed": {{"A": "HH:MM", "B": "HH:MM", ...}}}}."""


# --- X06c triage: five incidents in one system ---

INCIDENTS_X06C = '''I1: disk-a@mail- net@backup- disk-c@auth! mail@vault- audit@report! gate@backup- backup@net- ledger@gate! search@portal!~ feed@auth- queue@feed-~ index@report! vault@index-~ cache@gate! relay@mail-
I2: auth@feed! disk-a@queue- store@cache! cart@index- index@auth! cache@vault- mail@report- report@disk-a- feed@portal! billing@report! relay@vault-~ backup@net-~ gate@disk-a! vault@cart!~ search@disk-c!~ queue@gate! audit@billing!
I3: queue@store- ledger@disk-b- billing@ledger! backup@store- relay@queue-~ cart@portal- gate@cache! mail@backup- disk-c@vault- vault@disk-a- search@feed!~ disk-b@audit- report@portal-~ disk-a@index! portal@net! index@mail-
I4: disk-c@backup- disk-b@gate- portal@auth- net@gate-~ ledger@cache! cart@store- mail@disk-c- feed@relay! backup@disk-a!~ dns@net- cache@store- auth@disk-a- gate@index! audit@report! store@queue- queue@dns-
I5: report@vault! disk-c@billing! net@billing! disk-a@cart-~ gate@ledger! mail@disk-b- billing@ledger! audit@auth- queue@ledger! search@relay- relay@search- backup@cache- auth@backup- cart@vault- vault@ledger-'''

GRAPH_X06C = """gate needs auth, cart
auth needs store, vault
cart needs cache or store
cache needs disk-a
store needs disk-b
vault needs dns or disk-b
search needs index
index needs disk-a, feed
feed needs two of mail, relay, queue
mail needs dns
relay needs dns, net
queue needs disk-b, net
report needs store, feed
billing needs auth, ledger
ledger needs disk-c
audit needs ledger or report
portal needs gate, search or report
backup needs two of disk-a, disk-b, disk-c
dns, net, disk-a, disk-b and disk-c need nothing"""


def x06c(incidents):
    return f"""Find the faults behind five separate incidents in the same system. The incidents have nothing to do with each other.

Services and what each one needs. "A or B" means that one working service of the two is enough. "two of A, B, C" means that at least two of the three must work. Commas join separate needs, and all of them must be met; in "gate, search or report" the needs are gate, and one of search and report.
{GRAPH_X06C}

Rules, for each incident on its own:
1. A service is down if it has a fault of its own, or if one of its needs is not met. Otherwise it works.
2. An alert from a trusted monitor is true: the service is down. A trusted monitor whose service is down always raises an alert, so a trusted monitor without an alert means that its service works.
3. A monitor is not trusted if it is marked flapping, or if it runs on a service that is down. What an untrusted monitor says, or does not say, proves nothing.
4. The right explanation is the smallest set of services with a fault of their own that fits everything the trusted monitors say. Smallest means the smallest number of faults.

Monitors are written as service@host: the service watched, and the service the monitor runs on. "!" after it means that the monitor raises an alert, "-" that it does not, and "~" that it is flapping. Every monitor of an incident is listed.
{incidents}

For each incident return
- faults: the services with a fault of their own.
- down: every service that is down, including those with a fault of their own.
- untrusted: the watched services whose monitor is not trusted.
Shape: {{"I1": {{"faults": [...], "down": [...], "untrusted": [...]}}, "I2": {{...}}, ...}}."""


# --- X07c fast-agentic: file system with save, load and swap ---

STEPS_X07C = '''1 write plan/c = grey
2 write plan/b = rose
3 write live/a = grey
4 append plan/b + lime
5 set guard = store/, live/b
6 link store/b -> plan/b
7 move plan/b to live/a
8 unless plan/c reads rose-lime: copy live/a to store/a
9 restart
10 write store/b = red
11 append store/a + rose
12 save
13 unless plan/b reads rose-lime: copy live/a to live/b
14 if store/b reads red: swap live/a and store/b
15 set guard = store/, plan/c
16 move plan/a to store/c
17 swap store/b and plan/c
18 restart
19 append store/b + rose
20 append store/b + lime
21 write live/b = pink
22 append store/b + pink
23 load
24 copy plan/b to store/b
25 copy store/b to live/b
26 set guard = plan/, live/a
27 append store/a + pink
28 append store/b + gold
29 restart
30 swap live/b and store/b
31 save
32 if live/b reads red: move live/b to store/b
33 set guard = live/, store/c
34 link live/b -> live/a
35 link store/a -> plan/c
36 restart
37 append store/a + gold
38 load
39 link plan/c -> store/a
40 write plan/a = rose
41 copy store/b to plan/c
42 append plan/c + grey'''


def x07c(steps):
    return f"""Replay these steps on an empty file system and report the end state.

Every path holds nothing, a file with a text in it, or a link to another path.
- "write P = w": follow P if it is a link, and again if that is a link, until a path that is not a link. Put a file with text w there, whether or not a file was there before.
- "append P + w": follow P in the same way. The file there keeps its text and gets "-w" added, so "red" becomes "red-blue".
- "link P -> Q": P itself becomes a link to Q. Whatever P was before is gone. P is not followed. Q may hold nothing.
- "copy P to Q": read the text at P, following links. Then do the same as "write Q" with that text, following links at Q.
- "move P to Q": the entry P itself, file or link, goes to Q and replaces whatever Q was. Nothing is followed. A moved link keeps its target path. P then holds nothing.
- "swap P and Q": the entries P and Q themselves change places. Nothing is followed. Both must hold something.
- "set guard = ...": writes a new guard list. It replaces the whole earlier list, but is only loaded at the next restart. "restart" does nothing else. No guard is loaded at the beginning. An entry that ends in / guards every path that begins with it.
- "save": remembers all files and links as they are now. "load": puts all files and links back as they were at the last save; a path that held nothing then holds nothing again. Guard lists are neither saved nor put back, and the memory can be loaded more than once.
- "if P reads w: step": carries out the step only if following P leads to a file whose whole text is w. "unless P reads w: step": carries out the step only if that is not so, for example because there is no file. A step not carried out for this reason is skipped, not denied.
A step is denied and does nothing if it would change the entry at a path on the loaded guard list. write, append and copy change the path reached after following links. link changes P. move and swap change both P and Q. set guard, restart, save and load are never denied.
A step also does nothing if it has to read or extend a text, or move or swap an entry, where there is none. Call such a step failed, not denied. If a step would be both, it is denied.
Links always point to a path, not to a particular file. If something else is placed at that path later, the link leads to it.

Steps:
{steps}

Return
- reads: for the moments right after step 10, step 20 and step 30, the text that reading each of the nine paths plan/a to store/c gives, following links; null where there is none.
- files (path to text) and links (path to target path) at the end.
- the numbers of the denied, failed and skipped steps.
Shape: {{"reads": {{"10": {{"plan/a": "red", "plan/b": null, ...}}, "20": {{...}}, "30": {{...}}}}, "files": {{"plan/a": "red-blue", ...}}, "links": {{"live/a": "plan/a", ...}}, "denied": [1, ...], "failed": [...], "skipped": [...]}}."""


ITEMS_C = (lambda: x01c(TRACES_X01C),
           lambda: x02c(CHANGES_X02C, RECORDS_X02C),
           lambda: x03c(),
           lambda: x04c(LOTS_X04C, OPS_X04C, CORRECTIONS_X04C),
           lambda: x05c(MINUTES_X05C, AWAY_X05C, FRESH_X05C, CHANGES_X05C),
           lambda: x06c(INCIDENTS_X06C),
           lambda: x07c(STEPS_X07C))
