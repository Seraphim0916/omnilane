# Benchmarks

Two separate tools live here.

| Tool | File | What it measures |
|---|---|---|
| `omnilane benchmark` | `workloads.tsv` | Three trivial, fixed prompts; checks that a vendor answers at all and what a call costs. |
| `omnilane workload-suite` | `real-workloads.tsv` | Twenty real-work items in two tiers, each with a deterministic check. **smoke** (10): easy items that show a vendor answers real work at all. **hard** (10): items meant to separate model tiers (multi-function bug with hidden edge cases, behaviour-preserving O(1) refactor, boundary off-by-one, one subtle defect among distractors, a two-setting interaction, answers that need two far-apart facts in a 17 KB document, a mechanical rename with traps, Taiwan wording, a dependency-ordering plan). Used to test whether the routing table's lane choices hold up on actual work. |

## Why the second one exists

The scores behind `routing.yaml` come mostly from public benchmark numbers. They say
which model is strong on average, not whether the model a lane picks solves *your*
kind of task, or whether a cheaper row in the same lane would have been enough.
The suite gives each lane a few concrete questions with a pass/fail answer so you can
compare the table's claim with a measurement, at a cost of about ten requests per
vendor.

## Running it

```bash
# Dry-run (default): resolves the route for every item, sends nothing,
# prints the estimated number of real requests per vendor.
omnilane workload-suite --vendor claude

# One real pass. Needs --run, an explicit per-vendor cap, and an output file.
omnilane workload-suite --run --vendor claude --max-items-per-vendor 10 \
  --out /tmp/lane-pass.json --label lane-pass

# Control: the same items on one fixed cheap model, to see whether the lane's
# choice was necessary. --tier picks smoke, hard or all; --repeats runs every item N times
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
  `benchmarks/fixtures/NAME.txt`.

Checkers are fixed before any model run; if one proves wrong, record both verdicts instead of editing it
to fit an answer. Code-producing items are scored by running the model's code (`code_cases.py`) after an AST
screen (imports allowlist, no dunder access, no `open`/`exec`/`eval`) inside a child Python with
`-I`, a scratch `HOME`, a CPU limit, no file-write quota and a timeout. It is a best-effort
guard for small snippets from a read-only vendor run, not an OS sandbox.

Every item has a known-good and a known-bad answer under `tests/fixtures/workload_answers/`;
`tests/test_workload_suite.py` checks that the scorer accepts the first and rejects the second.

## Limits

* Ten items are a spot check, not a ranking. One pass gives one sample per model per item;
  repeat the run before drawing a conclusion from a single failure.
* The smoke long-document item is about 4 KB and the two hard ones about 17 KB. They test retrieval and
  combining facts over a short document, not the 100k-token behaviour the `long-context` lane is ordered on.
* `live-search` (needs the web), `ui-draft` (needs visual judgement) and `coding-overflow`
  (quota relief only) have no item.
* The Traditional Chinese item is a floor check (facts, length, script, vocabulary), not a taste score.
