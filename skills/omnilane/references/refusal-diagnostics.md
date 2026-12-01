# Refusal and runtime proof diagnostics

The JSON looks like this (a Claude Haiku 5.5 medium caller, ceiling 25, asking
`consult` for Opus 5.5 xhigh on a host that has not proven Luna yet; fields abridged,
`eligible_lanes` shows one of seven):

```json
{"allowed": false, "code": "target-above-effective-ceiling", "failed_gate": "downward-ceiling",
 "required_caller_effort": "xhigh", "next_command": "omnilane list",
 "lane_requirement": {"target": "gemini/gemini-3-8-flash", "score": 31, "required_caller_effort": "xhigh", "lane": "consult"},
 "eligible_lanes": [{"lane": "triage", "target": "codex/gpt-6-luna-high", "score": 21, "transport_verified": false}]}
```

`eligible_lanes` is every lane you can reach right now. Moving to one of them is
right only when that lane also fits the work. If the work needs the refused
lane's quality, do not downgrade it: report the refusal, `required_caller_effort`
and the eligible lanes to the operator and wait. The same holds when your
operator's rules say a reroute needs their approval.

| `failed_gate` / `code` | Meaning | Do this |
|---|---|---|
| `caller-identity` · `missing-caller-context` (no vendor CLI ancestor) | no launching vendor CLI was found | a human operator adds `--operator-asserted-human`: this is the human operator's statement, never a flag for models; a model supplies its caller context or its own inherited worker |
| `caller-identity` · `missing-caller-context` (Codex compound command) | the surrounding shell hid the direct child's identity | run the omnilane command alone as the only command, without `;`, `&&`, a pipe or a subshell |
| `caller-identity` · `missing-caller-context` (unscored model) | this model has no row in the approved score table yet; unscored callers are refused by design until a release updates the table | use your own sub-agent with `--inherit` and a capability file from `omnilane native-context --vendor V --model M --inherits-caller-runtime`; repeating `whoami`, downgrading or assigning a provisional ceiling cannot authorize a lane |
| `caller-identity` · `missing-caller-context` (other) | no usable caller context reached the gate | follow `next_command`; run `omnilane whoami` alone to inspect the remaining identity problem |
| `caller-identity` · `invalid-degraded-caller` | a context file is marked `effort_unverified` but is not its model's lowest row | use the file `whoami` writes; do not edit it |
| `downward-ceiling` · `target-above-effective-ceiling` | the target scores above you | a fitting lane from `eligible_lanes`, or report `required_caller_effort` to the operator |
| `target-transport` · `runtime-mapping-unverified` / `unknown-target-runtime` | you are identified; this host has not (or no longer) proven that target. Usually a vendor CLI updated itself | tell the operator to run `omnilane resign` (an approved update is re-pinned with zero model requests); meanwhile a fitting lane from `eligible_lanes` whose `transport_verified` is true |
| `target-transport` · `runtime-mapping-unverified` with `dispatch_mismatch_config_ids` and a reason that says the row "was answered by a different model" | an earlier dispatch on this row was answered by a different model (`dispatch-model-mismatch`), so the row is refused until it is re-probed | a fitting lane from `eligible_lanes`; tell the operator the row; lifting it takes a newer probe (`omnilane resign --vendor VENDOR --full`) |
| `target-transport` · `runtime-mapping-unverified` with a reason that says "the dispatch confirmation store cannot be listed" (`next_command`: `omnilane doctor`) | `~/.omnilane/dispatch-confirmation/mismatch` exists but cannot be listed (permissions), or holds a record named `*`; no model answered wrongly, but every mapped row is refused until it is fixed. `dispatch_mismatch_config_ids` lists every row here too | tell the operator to run `omnilane doctor` and restore the directory (for example `chmod 700`) or remove the stray record; a re-probe does not help |
| `target-transport` · `selector-pending-recheck` | this selector previously passed but is now retained without dispatch authority after an environment failure | inspect the bounded failure/reset hint; retry `omnilane resign --vendor VENDOR` when the cause clears |
| `lane-disabled` · `lane-disabled` | the lane's whole chain is `off` (for example `arbitrate` by default); nothing is wrong with you or the transport | pick another lane that fits, or tell the operator the lane has to be enabled in `routing.local.yaml`; `omnilane resign` does not help |
| `native-capability` · `native-inherit-unavailable` | your capability file does not allow the inherited worker; `reason` says why | fix the file (`omnilane native-context …`) or drop the CLI-only flag named in `reason` |
| `invalid-policy-input` "transport contract evidence changed" | the overlay will not load; nothing is wrong with you or your target | `omnilane doctor`, then the operator runs `omnilane resign` |
| `inherit-requires-model-caller` | a human has no runtime to inherit | dispatch a lane |
| `transport-interrupted` (job result) | the Codex connection ended with `upstream_eof` or `upstream_error`; the task itself did not fail | No automatic continuation in work, sysops or advise (including persistent threads). Exit 75 preserves the original vendor exit and reason; fixed receipt text prints `omnilane jobs resume ID`. This explicit command checks only the job's exact marker, lists any live PID/start time and refuses while those remain; it never requires host-wide process stability. It validates the original session and current caller, then creates a policy-checked job continuing that session with the same route/mode, never replaying the brief. Global inspection denial, unavailable sessions and authority failures still refuse. Completed turns retain output and original exit and offer `jobs result ID`. `--no-resume` remains accepted; `jobs retry ID` separately repeats the brief and still refuses sysops. See [manual continuation](../../../docs/codex-transport-recovery.md). |

Snapshot-only upgrades reuse unchanged request-selector proofs automatically,
including score/date-only changes; ceilings always come from the new table.
Do not ask an operator to re-sign solely because the snapshot changed. New or
changed rows and changed executable identities remain unverified; use the
refusal's exact `next_command` and `requires_gui_session`. Legacy format 1 works
for the release-pinned source snapshots. Unknown sources or damaged evidence
need inspection, not a blanket approval. Scheduled `omnilane resign --daily`
keeps nonzero failures and private local pending state shown by `omnilane doctor`.
No automatic provider probing, signer-policy change, or scheduler install is
part of this phase.

Environment-failed rows are retryable with `omnilane resign --vendor VENDOR`.
Non-interactive runs wait 20 hours per failed row; interactive runs or
`omnilane resign --retry-failed --vendor VENDOR` retry immediately without
approving signer changes. Failure proof and timestamp presence are pinned;
altered records are reported and never retried. Expired proofs use the
missing-row path and leave healthy rows alone. Conclusive model/effort mismatches
never retry automatically, including with `--retry-failed`: run `omnilane doctor`,
inspect the original request and CLI/provider routing, and correct the cause
before explicitly arranging fresh verification.

`doctor` and `doctor --json` report each unproven row as `WARN`, with its ID,
requested/observed model and effort (when recorded), failure class/reason,
last probe time, evidence paths only, and next step. An integrity refusal names
the affected evidence path and offers known-good backup restoration or explicit
fresh probing into a new directory. Follow those recovery steps; do not edit
digests or remove integrity fields, and preserve the existing signer approvals.

After a CLI update, runner change or probe-engine change from an approved
source, `omnilane resign` re-pins the vendor without any model request. Its rows
stay dispatchable as "pending dispatch confirmation" (`沿用自前一版工具、待派工確認`),
which `resign --check` and `doctor` show and do not count as a failure. Each
real dispatch reads the model the CLI reports: the requested model confirms the
row, another model refuses it (`dispatch-model-mismatch`) and withholds that
job's answer, missing model information leaves it pending. A Grok dispatch that
also billed a model other than the requested one (or its `-build` name) is
neither: the job fails (exit 1) with `out.txt` saying the row "also billed
MODEL, which its probe does not accept", its answer is kept in
`out.txt.withheld` (the ledger records `unexpected-model`), and the
row stays dispatchable and pending, not refused. Treat that job as failed;
retry or pick another lane, and report the extra model to the operator. Do not ask the
operator for a whole-vendor re-probe because a tool updated; that is
`omnilane resign --vendor VENDOR --full`, an explicit operator choice.

Source channels decide whether a changed executable may be carried or probed; they
do not by themselves authorize dispatch. `resign --check`
and `doctor` show executable kind, channels and observed team/identifier. Developer ID
sources require Apple's chain, team, identifier family and resolved installation
family. An independent adhoc channel permits new adhoc files at that location, but
cannot prove who produced them. Each changed file passes the source check again
before it is carried.
Invalid, unsigned macOS or unverifiable files always stop, including with
`--approve`. Source failures are distinct from login failures.
