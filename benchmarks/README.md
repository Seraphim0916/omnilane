# Benchmarks

Two separate tools live here.

| Tool | File | What it measures |
|---|---|---|
| `omnilane benchmark` | `workloads.tsv` | Three trivial, fixed prompts; checks that a vendor answers at all and what a call costs. |
| `omnilane workload-suite` | `real-workloads.tsv` | 45 real-work items in three tiers including **capability** (16 paired cases), each with a deterministic check. **smoke** (19): items a score-19 model (`claude-haiku-5-5` low) passed 3/3 in calibration, or that were written as easy items; they show a vendor answers real work at all. **hard** (10): items meant to separate model tiers (mental execution of a program, a regular expression checked against every date in 100 years, a puzzle with a unique solution, three subtle defects in docstring-versus-code review, counting matching lines in a 16 KB log, a three-hop lookup in a 14 KB handbook, a sequence of edits at scale with arithmetic, a twelve-step dependency order, Taiwan wording). A **routing smoke / regression suite**: it shows that a lane answers real work and catches a lane that broke. It is not ranking evidence (see Calibration result). |

## Why the second one exists

The scores behind `routing.yaml` come mostly from public benchmark numbers. They say
which model is strong on average, not whether the model a lane picks solves *your*
kind of task, or whether a cheaper row in the same lane would have been enough.
The suite gives each lane a few concrete questions with a pass/fail answer, as a smoke and
regression check that a lane still does real work, at a cost of about ten requests per vendor. It
does not rank models: in calibration the cheapest Claude row passed nearly every hard item, so a
pass here does not show that a stronger row was unnecessary (see Calibration result).

## Running it

```bash
# Dry-run (default): resolves the route for every item, sends nothing,
# prints the estimated number of real requests per vendor.
omnilane workload-suite --vendor claude

# One real pass. Needs --run, an explicit per-vendor cap, and an output file.
omnilane workload-suite --run --vendor claude --max-items-per-vendor 10 \
  --out /tmp/lane-pass.json --label lane-pass

# Control: the same items on one fixed cheap model, to see whether the lane's
# choice was necessary. --tier picks smoke, hard, capability or all; --repeats runs every item N times
# (1..5) and the report gives pass counts such as 2/3 per item.
omnilane workload-suite --run --vendor claude --model claude-haiku-5-5 --effort low \
  --tier hard --repeats 3 --max-items-per-vendor 10 --out /tmp/control.json --label control
```

The estimated number of real requests is items x repeats per vendor (printed by the dry-run);
a hard ceiling of 100 requests per vendor applies.

* Each item goes through the normal `dispatch.sh` path (`--background --single-shot --mode advise`,
  an empty temporary work directory), so the downward-ceiling policy, overlay checks and
  quota preflight apply exactly as for any other dispatch. A lane the caller may not reach is
  reported as `unavailable`, never worked around.
* Parallelism is capped at 2 (`--jobs`, default 1). `--max-items-per-vendor` is 1..50.
* Results are TSV (`--out file.tsv`) or JSON (`--out file.json`): status, pass/fail, model and
  effort actually used, wall latency (`latency_s` = dispatch submit `submit_s` + job wait `wait_s`; the
  submit part is policy and overlay checking, not the model), API time (`api_ms`, model call only),
  input/output/cache tokens and cost where the
  vendor CLI reports them (Claude does), the job id, and `over_cap` when the output tokens
  exceed the item's `max_output_tokens` budget.
* `error`, `timeout`, `unavailable` and `checker_error` are not counted as failed answers; the
  summary reports the pass rate over scored items separately.
  A checker's own timeout (an answer that loops forever inside the sandbox) is different: it is a verdict, `failed`.
* Ctrl-C stops scheduling at once: queued items are not sent, in-flight jobs are cancelled with
  `jobs cancel`, every planned run gets a `cancelled` record, the partial `--out` file is written
  and the exit status is 130.
* A job that does not finish within the wait limit is cancelled (status `timeout`).
* Items that run model code need the OS sandbox below. When it is unavailable, `--run` stops before
  any request is sent (exit 2, naming the items); a checker that still finds no sandbox reports
  `unavailable`, which is not a failed answer. `OMNILANE_CHECKER_SANDBOX=off` forces that state.
* Job directories stay in `~/.omnilane/jobs/` (the ids are in the result file); remove them with
  `omnilane jobs rm ID` when you no longer need the evidence.

## Suite format (`real-workloads.tsv`)

Tab separated; `#` lines are comments. Columns: `id`, `tier`, `category`, `lane`,
`max_output_tokens`, `scoring`, `prompt`.

* `lane` is a `routing.yaml` lane the item is meant to exercise.
* `max_output_tokens` is the answer budget. The Claude CLI has no hard output cap flag, so the
  runner records the real count and flags overruns instead of truncating (a cap would also
  truncate thinking tokens and turn a good answer into a false failure).
* `scoring` is `regex:PATTERN` (searched in the whole answer) or `checker:NAME[:ARG]`, which runs
  `benchmarks/checkers/NAME.py RESPONSE_FILE [ARG]`. A checker prints one JSON line
  `{"pass": bool, "detail": str}`.
* `prompt` is self-contained. `\n`, `\t`, `\\` are escapes; `{{fixture:NAME}}` inlines
  `benchmarks/fixtures/NAME.txt`. Explicit `.log` names use that suffix instead.
  Expanded prompts allow 24,000 bytes for smoke and 65,536 for hard and capability.

### Paired capability cases

Use `omnilane workload-suite --tier capability` to preview the 16 cases.
Each pair W01–W08 changes one condition governing the correct answer. Cases cover
mutation testing, release evidence, incident timelines, usage reconciliation,
scheduling, triage, event replay and a Taiwan maintenance notice. Rebuild the
paired TSV rows and two synthetic, seeded incident logs with
`python3 -B benchmarks/build_capability.py`. The log sizes and hashes are in
`fixtures/w03-manifest.json`. The checker parses data only, including candidate
test rows. It never runs supplied code.

The checker awards 40 points for correctness, 25 for evidence, 15 for constraints,
15 for schema and 5 for presentation. Duplicate IDs cost two schema points.
Passing requires at least 90 and no veto. HV-01 through HV-06 cover conflicting
answers, invented totals for unknowns, missing rollback time, invented evidence,
repeated actions or terminal reversals, and inverted or dropped notice facts.
The notice rubric checks explicit wording and facts. It cannot assess fluency.

### Hard cases

`hard-workloads.tsv` holds X01–X08 as pairs a and b, one pair per lane in the same order as W01–W08, and a clearly
harder variant c of X01–X07: 23 items. It is a separate suite, so the size and the hash of `real-workloads.tsv` do
not change:

`omnilane workload-suite --suite benchmarks/hard-workloads.tsv`

The cases need several interacting rules to be applied together: repairing a queue module, a release gate with
conflicting records, a lease history across skewed clocks, a ledger with late corrections, a maintenance schedule,
a fault diagnosis, guarded file steps, and a Taiwan customer notice built from conflicting notes. All data is invented.
Rebuild questions with `python3 -B benchmarks/build_hard_items.py`, then answers with
`python3 -B tests/hard_item_solvers.py`. The solvers read the finished prompt text, check that the solution is unique,
and write the key, the stored answers and `tests/fixtures/workload_answers/X-derivations.md`.

`checkers/hard_items.py` gives 100 points in total over separate components; passing needs 90. In a and b any single
mistake ends below 90. Variant c has many small parts, so a small mistake can still pass: compare its raw scores.

Answers are read as they are written. Only blanks, a code fence, the order of keys, the order of a list that is a set,
and a whole number written as `41.0` cost nothing. A sign, a unit, a suffix, or two different values for the same thing
lose the component. An answer without a readable JSON object, or with two different final objects, scores 0;
two objects that list the same things in another order also count as different.

X08 measures facts and hard writing rules, not taste. The notice must tie each number to its crop and each date to its
delivery or to the reply, with weekday and time of day, and must not contradict the notes. The usual Taiwan ways to
write a date, a weekday and a time are accepted. The reading is done by rules, so an unusual but correct sentence can
lose points: read the detail before drawing a conclusion from one X08 score.

Variants a and b always run together. A cap that would split a pair is rounded down, with a note in the report; a cap
of 1, or `--item` with one half of a pair, is refused. Pairs come first, then variant c.

For items with raw scores the summary also has `mean_score` (over the scored answers, counted in `mean_score_over`),
`exactly_100`, `component_scores` and `unscored`. Unscored answers are not in the mean, so read both together.

In the other suites, with a cap below the filtered count, selection rotates through tiers in first-seen
order and retains order within each tier. Uncapped and single-tier order is unchanged.
JSON reports include `tsv_sha256` for the original file and `suite_sha256` for
the unfiltered bundle. The latter hashes compact UTF-8 JSON of `suite_files`,
a sorted map of relative paths to SHA-256 digests covering the TSV, prompt
fixtures, checker scripts, local imports and referenced expected answers.

Checkers are fixed before any model run; if one proves wrong, record both verdicts instead of editing it
to fit an answer.

### Isolation model for code-running checkers

Model-written code is untrusted. `code_cases.py` and `regex_cases.py` run it only through
`benchmarks/checkers/_sandbox.py`:

* **Boundary: the OS.** On macOS the child runs under `/usr/bin/sandbox-exec` with a deny-default
  profile: no network, no fork, no exec except the pinned interpreter (resolved through symlinks),
  file reads limited to the interpreter's own runtime directories, system libraries and a private
  scratch directory, file writes limited to that scratch directory. The profile is built per run
  and a self-test (a child that tries to write and read outside, connect, and start a shell) must
  show confinement before the first answer runs; otherwise the checker reports `unavailable`.
  There is never a fallback to the AST screen alone. Linux is not implemented and reports `unavailable`.
* **Limits.** CPU time, output and file size (32 MiB), open files, process count, its own process group
  (killed at the timeout), a scrubbed environment (`HOME` and `TMPDIR` are the scratch directory) and a
  resident-memory watchdog (1 GiB, polled; see Known limits).
* **The AST screen is only a pre-filter** (import allowlist, no dunder access, no `open`/`exec`/`eval`,
  no `match`); it is not the boundary and can be bypassed through modules that carry `sys`.
* **A pass is proven by the harness, not by exit status, and not by anything the answer can write.** The
  sandboxed child only observes: it runs the answer on inputs the parent wrote (`inputs.json`) and reports
  what came back on a line `RESULT <nonce> <json>`; the nonce is sent on stdin and read only after the work
  is done. Every expected value is computed in the parent by reference code the child never sees, so a
  forged line has to carry the right answers, which is solving the task. Exiting early (status 0 included),
  crashing or hanging never produces the line. The speed check of `lru_refactor` is the parent's own
  8-second clock, and exception text from the answer is not copied into results.
* **Test-writing item (`tests-slugify`).** The model's test file is parsed, never run. The parent reads the
  literal `self.assertEqual(slugify("text"), "expected")` pairs (also inside a `for` loop over a literal table,
  either argument order), needs at least 4, computes the real outputs of the correct implementation and of four
  broken ones itself, and passes only if the correct one satisfies every pair and each broken one violates at
  least one. Anything that is not such a literal check earns nothing, so a file that forges a summary, reads the
  implementation's source, or exits early has no way to score. The cost: the prompt asks for that form, and a
  model that writes its checks differently fails with "found only N checks".
* **Known limits.** `sandbox-exec` is
  deprecated by Apple but ships with macOS. File metadata (existence, size, times) of the interpreter's parent
  directories is readable, as is `sysctl` data. macOS refuses to lower `RLIMIT_AS`
  (`setrlimit` fails with "current limit exceeds maximum limit"), so memory is bounded by a watchdog that polls
  `proc_pid_rusage` every 5 ms (physical footprint: resident plus compressed pages) and `ps` every 0.25 s; the
  child is killed within a few milliseconds of crossing the limit, so even a one-line allocation of a gigabyte is
  stopped, but the process can still briefly overshoot by what it touches in that time. The profile was checked against Apple's shipped
  profiles (`bsd.sb`, `application.sb`, `system.sb` under `/System/Library/Sandbox/Profiles`) for the operations
  it uses and then validated by running it (`tests/test_workload_sandbox.py`). The twelve hostile payloads of
  the independent review, plus two forged-result probes, are regression tests there.

Every item has a known-good and a known-bad answer under `tests/fixtures/workload_answers/`;
`tests/test_workload_suite.py` checks that the scorer accepts the first and rejects the second.

## Limits

* Ten items are a spot check, not a ranking. One pass gives one sample per model per item;
  repeat the run before drawing a conclusion from a single failure.
* The smoke long-document item is about 4 KB and the two hard ones about 14 KB and 16 KB (the two retired hard-to-smoke long-document items are 17 KB). They test retrieval and
  combining facts over a short document, not the 100k-token behaviour the `long-context` lane is ordered on.
* `live-search` (needs the web), `ui-draft` (needs visual judgement) and `coding-overflow`
  (quota relief only) have no item.
* The Traditional Chinese item is a floor check (facts, length, script, vocabulary), not a taste score.

## Calibration result

Two rounds, 56 requests sent (four more were refused by the host before any job), `claude-haiku-5-5` low as the cheap
control (about USD 0.1 in total). Round 1: nine of ten hard items passed every scored repeat. Round 2, with nine harder replacements: nine of nine passed 3/3. Only the Taiwan wording item
failed (1 of 3: the reply lacked the usual Taiwan terms for information/message). So a cheap row passes almost everything here:
the suite does not separate model tiers, and no stronger row was run. Use it as a smoke / regression check, not to
choose between models. Per-item results are in the calibration history below and the PR description.

## Calibration history

Round 1 wrote ten hard items (ids `h-*`). `claude-haiku-5-5` low passed nine of them 3/3 (29 of 30 requests scored; one was refused by the host before any job started), so those nine were reclassified `smoke` and replaced once by nine harder items (`h2-*`). Checkers are fixed before any model run; neither round loosened a checker after seeing answers (the round-1 smoke planning checker was loosened once, with both verdicts reported).
