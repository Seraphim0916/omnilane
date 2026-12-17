# Lane evidence audit — 2026-12-06 (approved; three edits approved by the chief controller 2026-12-06 and retroactively by the operator 2026-12-14 with 「補核准」, ui-draft withdrawn)

Scope: every lane of the shipped `routing.yaml`, graded on the evidence this repository holds for its default choice. Nothing here calls a model: all numbers come from `docs/reports/aa-v5.0.2-extract-2026-12-01.json` (snapshot `aa-v5.0.2-2026-12-01-v1`, 5 days old on 2026-12-06) through `scripts/aa_rebaseline.py lanes` and `value`, plus the workload-suite reports of PR #239 and the local job records. The full ledger, one row per lane, is `docs/reports/lane-evidence-2026-12-06.tsv`.

## Grading

A kind of evidence counts only when a different party measured it. Every lane's measurement comes from one party (Artificial Analysis), so the best possible grade today is THIN.

- STRONG: two independent measuring parties, both under 45 days old, neither contradicting the head.
- THIN: one party, or older than 45 days.
- NONE: nothing measures the lane's own job on the head row.

The workload suite (PR #239, 2026-12-05/06) is recorded but does not lift a grade: it ran only rows a ceiling-41 caller can reach, never a head, and its cheap control (`claude-haiku-5-5` low, AA score 19) passed nine of ten hard items three times out of three, so a pass cannot show that a stronger row is needed. Job records count dispatch outcomes (exit status), not answer quality.

| Grade | Lanes |
|---|---|
| STRONG | none |
| THIN (10) | hardest-coding, bulk-mechanical, triage, hard-judgment, taste-final, consult, ui-draft, long-context, fast-agentic, coding-overflow |
| NONE (2) | live-search (AA omniscience measures recall, not realtime retrieval), arbitrate (ships off) |

## Findings and the three edits in this patch

Where the evidence supports the current head, the lane is unchanged.

| Lane | Finding on the 2026-12-01 snapshot | Edit |
|---|---|---|
| fast-agentic | The head `gpt-6.1-sol medium` (AutomationBench 0.626, 4.4 min/task, $389) (marked deprecated in the AA data) is beaten on AutomationBench, minutes per task and cost by `gpt-6.2-sol low` (0.632, 1.6 min, $224), whose Terminal-Bench 4.0 is lower (0.379 against 0.480); `gpt-6.2-sol medium` (0.703, 3.7 min, $405) beats it on AutomationBench, minutes per task and Terminal-Bench 4.0 (0.561) and costs 4% more. The lane's value gate stays suspended (no time-to-first-token is published), so no rule produced this order. | The two GPT-6.2 Sol rows move to the front; nothing else reorders. |
| ui-draft | The value rule (`aa_rebaseline.py value`) picks `gpt-6.2-astra high` for callers at ceiling 60 and above: MMMU-Pro 0.877 against Carbon medium's 0.892 (inside the wide band), Terminal-Bench 4.0 0.601 against 0.606, index run cost $2007 against $5903. A second, independent audit found not enough evidence to move the head: Carbon medium is higher on the only image measure and no in-house visual item exists. Verdict: split between two audits. | Flagged, not patched: the head stays `gemini-4-carbon-medium`. |
| hard-judgment | The rule lists `gemini-4-argon-high` fourth; its integer score rose from 50 to 51 in this snapshot. | `gemini-4-argon-high`, `-hydrogen-high` and `-neon-high` move up together from the Gemini tail (Hydrogen must follow Argon directly; `tests/test_native_hydrogen_regression.py`). |
| long-context | The rule's chain now ends with `gpt-6-luna xhigh`, which the chain lacks. | Row inserted ahead of Luna high and low. |

Unchanged, with the evidence that supports the head:

- hardest-coding: the head is the value rule's first pick; Carbon high is 0.011 ahead on Terminal-Bench 4.0 at 3.3 times the index cost. The one rule difference (Argon medium's position) is the documented 2026-11-17 choice.
- bulk-mechanical: the head is within the wide band of the best row (0.561 against 0.571) at $405 against $5687. The rule's own per-ceiling comparison prefers `gpt-6.1-sol medium` at ceilings 52-53 by $16 of index cost for 0.081 of Terminal-Bench 4.0; the chain keeps the better row.
- hard-judgment head, taste-final, consult: rank 1 on their measure, or the lane is purpose-ordered.
- triage: the head is the cheapest adequate row. The tail puts three Gemini 4 rows ($1768-$5687, 8.3-24.6 min/task) ahead of `claude-haiku-5-5` ($40-$73, 2.2-4.1 min/task); that order is the documented 2026-11-13 choice for Antigravity hosts (see the lane comment in `routing.yaml`) and is flagged here, not edited.
- coding-overflow and live-search: the head is `grok-4.7 high`. AA puts it last or next to last on its measures (Terminal-Bench 4.0 0.247 against 0.540-0.616 for the Gemini 4 rows; omniscience 30.0 against 43.7-53.8), but both lanes are ordered for quota separation or realtime X search, which AA does not measure. Not edited; needs an operator decision with a job-level test (see the TSV plan column).

## Not verified

- Whether any head row answers real work better than the next row down: the suite cannot separate tiers yet.
- Time-to-first-token of any Codex row (not published).
- Which plans can call Gemini 4 rows on non-Ultra accounts.
