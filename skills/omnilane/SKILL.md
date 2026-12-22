---
name: omnilane
description: 'Universal model-routing table + cross-vendor dispatch for ANY harness (Claude Code, Codex, Grok Build, Antigravity). Use when delegating subtasks, choosing a model for work, planning multi-part tasks, or when asked about model routing, delegate, dispatch, which model, tier selection, escalate, 派工, 模型路由. Controllers work directly by default. Use dispatch only under rules.d/60 §1.'
---

# omnilane — one routing table, every harness

You are the **commander**: the main loop of Claude Code, Codex, Grok Build or
Antigravity. omnilane gives you one table that says which model does which kind
of work, and one command that hands the work to it. Follow the steps in order.

**What you keep for yourself:** planning, writing task briefs, reading results,
acceptance, replies to the operator, `git commit`/`push`, governance edits.
Do authorized work directly by default and attach evidence. Verify first when unsure.
Dispatch only per rules.d/60 §1 for required remote execution, substantial independent
parallel work, required zero-context review or controller context/quota exhaustion.
Honor explicit delegation instructions and prohibitions, including for native agents.
Only optional delegation unavailable for tool reasons can return to the controller.
Never bypass safety, permission or executor refusals or replace independent review.
A worker executes its one task and never dispatches again.

Commands below are written `omnilane …`. If that is not on `PATH`, use the bundled `bin/omnilane` from this skill's plugin root (typically `~/.gemini/config/plugins/omnilane` for Antigravity CLI), or
`<omnilane-repo>/bin/omnilane …`; `omnilane route …` is the same as
`<omnilane-repo>/scripts/dispatch.sh …`. `/absolute/repo` below always means the
project the work is about, not omnilane's own directory.

**Run every omnilane command as the only command of its tool call.** No
`; echo $?`, `&&`, pipe or `F=$(…)`. Read output and exit code from the tool
result; when a later command needs a path that an earlier one printed, type the
path into it. (Codex cannot be identified through a wrapping shell; see Step 1.)

## Step 1 — Find out who you are

```sh
omnilane whoami
```

Success prints `omnilane: caller is <vendor>/<model>-<effort> (score N)` and the
path of a caller-context file. You do not pass that file on: every dispatch reads
the same identity by itself. N is your **ceiling**: you may dispatch only to a
target that scores at or below N. Nothing you say raises it. Codex means every
Codex surface here: CLI, desktop app and IDE (the latter two are "app-server").

| `whoami` says | Meaning | Do this |
|---|---|---|
| `caller is …` | identified | go to Step 2 |
| `degraded to its lowest-scored row … (ceiling N)` | Codex turn with no recorded effort (a heartbeat automation, or `codex` launched without `model_reasoning_effort`). You are held to your model's lowest score | carry on; low lanes work. A lane above the floor needs a session launched with an explicit effort, or the operator |
| `codex direct child CODEX_THREAD_ID is missing … (read from pid N, zsh)` | you wrapped the command. Codex starts `zsh -lc '<command>'`; one simple command becomes that process and is read, but `; echo $?`, `&&`, a pipe or `F=$(…)` leaves a shell in between | run the same omnilane command again as the only command of the tool call |
| `… rerun … outside the Codex sandbox` | process inspection, `~/.omnilane` writes and networking are blocked in the sandbox | request the unsandboxed run; do not retry inside it with a hand-made file |
| `no vendor CLI among this process's ancestors` or any other refusal | not readable | report the exact message to the operator. Only if the operator is unavailable: declare the **lowest**-scoring row of your model in a caller-context file (schema in the routing reference) and say so in your report |

Never raise a declared effort to unblock a target. Never pass
`--operator-asserted-human` for yourself: it is the human operator's statement.

## Step 2 — Pick the lane

Split the work into subtasks; give each one lane. `omnilane list` shows the live
table (local overrides win). Value lanes start with measurement-based picks and
then keep additional fallbacks; purpose-ordered lanes such as `consult` have a
different ordering. Dispatch checks local availability, transport proof, the
requested mode and your score ceiling before choosing an eligible candidate.
When a task fits two lanes, pick by what failure costs: unknown root cause or
correctness-critical → `hardest-coding`; a change you could specify line by
line → `bulk-mechanical`.

The table below describes lane purposes. `omnilane list` prints an option line
and one availability-based result per lane, such as
`hard-judgment: claude claude-opus-5-6 xhigh` or
`arbitrate: off - -`. Use `omnilane route --list --json` for the versioned
envelope (`lines`), or `omnilane route --explain LANE` for the ordered
candidates. These inspection commands do not prove that you can dispatch to a
row. Preview with `omnilane route --dry-run [flags] LANE "TASK"` to check the
actual dispatch gates without a provider call.

| Lane | Use for |
|---|---|
| hardest-coding | Hardest implementation, deep root-cause debug, correctness-critical edits |
| bulk-mechanical | Refactors, migrations, tests, review sweeps — mechanical endurance |
| triage | High-volume scans, first-pass filtering |
| hard-judgment | Architecture arbitration, deep reasoning, second opinions |
| taste-final | User-facing prose, prompt/doc polish, Chinese phrasing, style arbitration |
| consult | Direct named-model consultation; always keep `--vendor` |
| ui-draft | UI drafts only WITH design system / reference images; open-ended taste goes taste-final |
| long-context | Long-context synthesis; context size alone is not a quality result |
| fast-agentic | Fast multi-step agentic loops and multimodal checks |
| live-search | Realtime X/web search; non-Grok fallbacks provide generic web search, not equivalent X context |
| coding-overflow | Explicit Codex-quota relief; no automatic cross-vendor retry after provider failure |
| arbitrate | Disabled by default. The operator enables it with `arbitrate: vote codex,claude,grok -` in routing.local.yaml (1-4 voters; a `2` in place of the final `-` adds a rebuttal round). One quota hit PER VOTER PER ROUND; you chair and own the decision |

The shipped first choices below come from `routing.yaml`. Each row gives the
vendor, model, and effort. A final `-` passes no separate effort override; for
preset models the effort is in the model name. Local overrides take precedence.
Use `omnilane list` or `omnilane route --explain LANE` for the effective route.

<!-- BEGIN GENERATED FIRST CHOICES -->
| Lane | Shipped first choice |
|---|---|
| `hardest-coding` | `claude claude-opus-5-6 high` |
| `bulk-mechanical` | `codex gpt-6.2-sol high` |
| `triage` | `codex gpt-6.1-terra low` |
| `hard-judgment` | `claude claude-opus-5-6 xhigh` |
| `taste-final` | `claude claude-sonnet-5-5 xhigh` |
| `consult` | `claude claude-opus-5-6 xhigh` |
| `ui-draft` | `gemini gemini-4-carbon-medium -` |
| `long-context` | `codex gpt-6.2-sol high` |
| `fast-agentic` | `claude claude-opus-5-6 low` |
| `live-search` | `grok grok-4.7 high` |
| `coding-overflow` | `grok grok-4.7 high` |
| `arbitrate` | `off - -` |
<!-- END GENERATED FIRST CHOICES -->

No shipped chain contains a max row. If the operator requests one, pass the
exact vendor, model and effort explicitly; neither an override nor a higher effort
bypasses the score ceiling or runtime proof.

**When the operator names a model or asks a question:**

1. "Which model is good at X?" → answer from `omnilane list` (reading the table is your own work); do **not** dispatch.
2. A vendor in the effective `consult` chain (`claude`, `codex`, `grok`, `gemini` by default) → `omnilane route --vendor V consult "TASK"`. For any other vendor, check the effective chain with `omnilane route --explain consult` and ask the operator if it is absent; the vendor flag alone cannot add a candidate.
3. A model alias → pass its vendor, model and effort from the alias table in the routing reference. Never substitute another family.
4. No named target → classify into a lane and dispatch.
5. Unknown or ambiguous nickname → ask; do not guess or run.

Never drop `--vendor` to get a fallback; a missing explicit target fails clearly.

## Step 3 — Dispatch

**Read-only work** (reviews, questions, scans, second opinions) — the default
`advise` mode, 600 s per CLI call:

```sh
omnilane route <lane> "<task brief>"
```

**Anything that edits files, runs tests, builds or deploys** — all three flags,
every time. Without them you get a read-only worker that produces nothing:

```sh
omnilane route --mode work --workdir /absolute/repo --timeout 3600 <lane> "<task brief>"
```

Without `--background` the command blocks and prints the worker's answer on
stdout. With it, stdout is just the job id; collect the answer in Step 5.
`--workdir` defaults to your current directory; a read-only worker can read it.
Put what the worker needs into the brief, or name the files by absolute path.

Long tasks are never truncated. Pure API targets receive the whole task and
report provider context errors (exit 2). File-capable CLI workers and native /
`--inherit` handoffs use a verified file in `--workdir/.omnilane-tmp/job-<UUID>/`
above the transport limit; other targets refuse. The named 1,048,576-byte guard
prevents runaway input, not context overflow. `--dry-run` never stages and lists
tier/delivery only when the task would go by file. The worker must read the entire referenced file and verify its
byte count and SHA-256 before acting; if it cannot, it must stop and report it.
Files expire at job/turn end; live follow-up files expire at close. Resend a brief
on a later thread turn if it needs to be read again. Use stdin (`-`) for large
dispatch tasks and `jobs send ID -` for large live follow-ups. For lifecycle and
crash recovery, see `docs/task-transport.md` in the omnilane repo.


Every task brief states the goal, the files, what must not be touched, the
acceptance criteria and the **exact verification command**. "Done" without
evidence is not accepted. For example:

```text
Goal: find which of the 40 files under /srv/app/logs/2026-09-19/ contain "ECONNRESET upstream".
Do not modify, move or delete anything.
Report: one line per matching file with its match count, then the total.
Verify with: grep -c "ECONNRESET upstream" /srv/app/logs/2026-09-19/*.log
```

Useful flags:

| Flag | When |
|---|---|
| `--background` | long tasks; returns a job id at once |
| `--timeout N` | cap for each CLI call (raise to 1200+ for hard-judgment / long-context) |
| `--job-timeout N` | one fuse over the whole dispatch incl. lock wait, retries, voters; off by default, 7200–14400 for full-repo audits, expiry returns 124 |
| `--thread NAME` | later dispatches must keep earlier context; a thread pins vendor, model, effort and workdir (`omnilane jobs threads`, `threads show NAME`, `threads rm NAME`) |
| `--vendor V [--model M] [--effort E]` | an explicit target; still subject to your ceiling |
| `--live` | require a resident session; only with `--background`. Grok live also requires explicit `--mode sysops` (current directory by default; override with `--workdir DIR`); never switch out of advise/work just to make a live request run. |
| `--single-shot` | one-shot background job; use this with `jobs wait` when no follow-up is needed. Mutually exclusive with `--live`. |
| `--idle-timeout SECONDS` | resident-session idle cap (default 900; 0 disables) |
| `--caller-context FILE` | only when you were handed a context as a worker, or for the last-resort fallback in Step 1 |
| `--mode sysops` | unrestricted native policy for service/host operations; per dispatch only, never a default, and the brief must name the allowed operations |
| `--dry-run` | print the decision without calling anything |

**A `work` worker cannot commit in a linked git worktree, and cannot run every
test.** Its sandbox writes only inside `--workdir`. A directory made by
`git worktree add` keeps its index under the main repository's `.git`, outside
that sandbox, so `git add` and `git commit` fail there with `index.lock:
Operation not permitted`; the sandbox also denies `ps` and local servers, so
tests that need them fail for the worker and pass for you. In such a brief say:
do not commit, run the new tests and the directly related test files, and
report exactly which ran. You then run the full suite outside the sandbox and
make the commit yourself. Do not widen the sandbox to the shared `.git`.

**`dispatch` and `jobs close|cancel|wait|rm` need `ps`, so they refuse inside
such a sandbox**, even with `--caller-context`. That refusal means "cannot
confirm", not "the process is dead". Rerun them outside the sandbox. Two cases
need no `ps` and are still answered there: a job with a recorded exit, and a
recorded PID that `kill -0` reports as gone. `jobs
status` still answers there: `unknown (ps blocked)`, or state `unknown` in
`--json`, is not an end state. In such a sandbox `tests/run.sh` says on one line
that `ps` cannot read start times, and the tests that start a job or check a
job's process fail.

`work` confines file and command changes to `--workdir` and disables the
worker's tool networking (not the model connection); `advise` is read-only with
the vendor's native web tools. Neither turns into `sysops` by itself. macOS Grok
`work` is blocked by default (its child-network isolation is Linux-only). The
operator may enable single-shot work **without isolation** using
`option.grok-macos-work: unconfined` in local routing only. When off, macOS work
chains skip Grok; explicit selection still refuses. When on, `doctor --strict`
fails. **Commander: when this host has the option on, every brief sent to Grok
must follow the ordered [worker-brief template](../../docs/grok-unconfined-work.md#required-task-brief-template).**
Same-directory
Codex dispatches are serialized by a lock; do not parallelize them yourself.

### Use native delegation when available

When the host supplies a native sub-agent, read the [native delegation procedure](references/native-delegation.md) before using `--inherit` or `--native-context`. Otherwise follow the CLI procedure above.

## Step 4 — If dispatch refuses

A refusal is one JSON line on stderr and no job exists. Read `failed_gate`,
`reason`, `next_command` and `eligible_lanes`, and act on them instead of guessing.
A lane refusal is followed by one summary line to paste into your report as
evidence; its `evidence=` path is the refusal, stored under
`$OMNILANE_HOME/refusals/`:

```text
omnilane refusal: failed_gate=caller-identity code=missing-caller-context reason="…" quote="…" evidence=/…/refusals/20261020-110627-82f995ed.json
```

If you then do the work yourself, record it with that path, so the operator can
see how often it happens (`omnilane stats self-exec --since 7d`):

```sh
omnilane self-exec record --refusal /…/refusals/20261020-110627-82f995ed.json --reason "why it could not be dispatched"
```

Read the [refusal and runtime proof diagnostics](references/refusal-diagnostics.md) before following a recovery path. Never fabricate or modify proof, raise the caller ceiling, or use a higher-privilege mode to bypass a refusal.

`omnilane resign --approve …`, `--record-signers`, `--trust-adhoc …`,
`--trust-origin VENDOR [--team TEAMID]`, `--trust-location VENDOR` and
`--revoke-origin VENDOR KIND` are operator actions. **An assistant must never execute
trust, approval, signer-recording or revocation commands itself.** Present observed
facts and the exact next command to the operator. `--trust-origin` requires a
terminal and explicit typed confirmation on each host, with no bypass. For adhoc
samples the operator must supply the independently confirmed team; never infer it
from history, messages or documentation. That form approves the whole team at that
location (`"identifier_family": ""` in `--check` and `doctor`): any program the team
signed there can pass the source check until the operator re-runs `--trust-origin
VENDOR` without `--team` on a verified factory sample. Say so when presenting it. `--approve` is one-shot and creates no
channel. Revocation overrides legacy overlay trust. Do not copy
`transport-origins.local.json` or evidence between hosts. `resign --init` now calls first-use enrollment on a staged policy, per vendor with
no recorded identity, path or policy entry. Initialization checks eligible executable
sources, refuses locally adhoc-signed samples and publishes trust only with
successful verified setup. Existing trust is not overwritten, and upgrades do not
silently trust scripts or non-macOS binaries.

A vendor CLI update, runner change or probe-engine change does **not** need a
re-probe: `omnilane resign` (or the daily job) re-pins an approved source at zero
model requests, and real dispatches confirm each row from the model the CLI
reports ("pending dispatch confirmation" in `resign --check` and `doctor` is not
a failure). Do not propose `omnilane resign --vendor VENDOR --full` (a whole-vendor
re-probe) unless the operator asks for fresh proofs.

After two failed attempts at a task, reassess the scope; an upward move needs the human. On vendor quota exhaustion (429, "stream disconnected", usage limit) send mid-tier coding through `coding-overflow`; never silently downgrade `hardest-coding` — wait or escalate.

## Step 5 — Collect, verify, close

A job id, a PENDING handoff, exit 0 or "scheduled" is **not** completion.

```sh
omnilane jobs wait JOB_ID       # wait for a one-shot job or an already-closing live session
omnilane jobs status JOB_ID
omnilane jobs result JOB_ID     # the worker's public result
```

Read the result, run the verification command from your brief (or send a second
worker to), and only then report. Other job commands: `cancel JOB_ID` (it signals
the worker's process group only when the job carries the supervisor marker, which
background jobs and `--job-timeout` jobs get, and every process in that group
descends from the worker; it checks again before SIGKILL. A foreground job without
`--job-timeout`, a job inside its caller's group (a script or a tool shell), a
pipeline such as `dispatch | tee`, and any job started by an older omnilane are
refused with exit 1 and the worker PID: end those from the shell or tool call that
started them, not with `kill` on a process group);
`send JOB_ID "<text>"` and `close JOB_ID` for a live session (Claude and Gemini
background jobs stay resident; Codex and Grok are single-shot unless `--live`,
and Grok live needs explicit `--mode sysops`, with the current directory as the default workdir); `retry JOB_ID --caller-context FILE` (keeps
the original target and never inherits an earlier human exemption);
`recommend`, `stats`, `audit` (read-only, never change routing);
`prune [--keep N] [--older-than DAYS] [--apply]` (preview unless explicitly applied).

How you hear about a background job finishing:

- **Codex:** before ending a turn with unobserved jobs, register an active
  callback: `scripts/completion-wakeup.py prepare` with the real controller
  thread, host, a unique run id and the exact job list, then the app's
  `automation_update` heartbeat tool, then record the receipt. On callback:
  `poll`, acknowledge, verify, acknowledge acceptance, and close the automation
  when every tracked job is handled. Details: `docs/completion-wakeup.md`.
- **Claude Code:** after `omnilane route --background`, run
  `omnilane jobs wait JOB_ID --timeout N` with the Bash tool's `run_in_background`.
  When it exits, the controller is woken: an idle one starts a new turn in the
  second the job ended, a busy one gets it right after its current turn (verified
  on Claude Code desktop 2.1.284; the terminal CLI was not tested). `jobs wait`
  gives up after 600 s by default (exit 124; the job keeps running), so make N at
  least the job's own timeout. Without such a waiter the completion inbox arrives
  only with the next prompt. Run the waiter bare, not as `jobs wait … | tail`:
  a pipeline reports `tail`'s exit status instead of the job's. While the job
  runs, the background waiter's output file stays empty, because `jobs wait`
  prints only when the job ends or the wait times out. An empty file means the
  waiter is still waiting, not that it returned early. `jobs wait` has no
  `--json` mode; poll `omnilane jobs --json status JOB_ID` for JSON.
- **Native sub-agents:** the host's own callback gives you the result; still
  ingest and verify it.

When the next step depends on the previous result, group the dispatches:
`omnilane goal open "<objective>" --workdir DIR`, then `goal dispatch <id> …`,
`goal note`, `goal status`, `goal close --summary`. A single obvious task is
dispatched directly.

If `goal dispatch` fails or its reply is lost, inspect `goal status` and the
associated job before submitting again. Journal reconciliation never launches
work; a new invocation, even with identical task text, is a new submission.
Unresolved reservations block further dispatch and closing. Do not delete or
rewrite ambiguous intent/claim records to force progress, and do not infer a
worker started from its allocated job directory or claim alone.

`omnilane doctor` reports health without repairing anything (offline unless
`--probe V`). `omnilane benchmark` prints a no-call route plan. `omnilane ui
start|status|url|stop` runs a read-only board of jobs; it cannot dispatch.

## Notes for your main model

These never widen what you may execute yourself. With no matching row, use the
lane table; do not assume an older model is equivalent.

Ceilings below use AA v5.1 scores in `aa-v5.1-2026-12-22-v1`
(approved 2026-12-22). The approved lane order does not change scores. With all targets
proven and available, a ceiling of 62 reaches Opus 5.6 xhigh for `hard-judgment`
and `consult`. At 59 those lanes start at Fable 5.2 xhigh and GPT-6.3 Astra
xhigh respectively; `hardest-coding` starts at Opus 5.6 medium. At 48,
`bulk-mechanical` starts at Sol medium and `fast-agentic` at Sonnet 5.6 low.
An inherited ceiling, failed host probe or quota can move the choice down.

The five Mythos 5.2 ceilings remain estimates from Fable 5.2 at matching effort.
Derived target-only bounds cannot authorize caller ceilings.

See [model and ceiling notes](references/model-notes.md).

## Reference

Approved snapshot `aa-v5.1-2026-12-22-v1` has 74 measurements, 6 derived scores, 76 aliases and 7 comparisons. Neon and Hydrogen XHigh are comparison-only. All four Helium selectors passed CLI checks on one host. Every Helium target requires exact host transport proof. Argon is unscored. See [evidence](../../docs/reports/aa-rebaseline-2026-12-22.md).

Read the [routing reference](references/routing-reference.md) for exact aliases, caller identity, context, job records and operator-only settings.
