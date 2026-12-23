# Upgrading & Earlier Release Notes

This document explains how everyday CLI upgrades work with omnilane's transport overlay and archives the detailed release notes for earlier versions (`v0.63.4` through `v0.5.1`).

- For the latest releases (`v0.67.0`, `v0.66.0`, `v0.65.0`, `v0.64.0` and `v0.63.5`), see [`README.md`](../README.md).
- For the complete chronological changelog, see [`CHANGELOG.md`](../CHANGELOG.md).
- For the full transport overlay verification and re-signing model, see [`docs/transport-overlay.md`](transport-overlay.md).

## How everyday CLI upgrades work

- **Same signer & install source (no probe cost):** When a vendor CLI updates, or when omnilane's runner or probe engine changes, `omnilane resign` (or `omnilane resign --daily`) re-pins the updated executable under the already approved source **without sending any model requests**. Previously verified rows continue dispatching as "pending dispatch confirmation", and each real dispatch confirms or refuses its row from the model the CLI actually reports.
- **Automatic re-pin on dispatch (`0.65.0+`):** `omnilane route` / `omnilane dispatch` performs the same 0-request in-place re-pin itself when it meets a stale vendor under an already-approved signer and install source, prints one `stderr` line and continues; any failed gate refuses without touching the overlay. Disable with `--no-auto-repin` or `OMNILANE_AUTO_REPIN=0`.
- **When probes run:** Only never-probed, expired, or changed selector rows cost probes. To re-verify an entire vendor anyway, run `omnilane resign --vendor VENDOR --full`.
- **Changed signer or install source (human approval required):** If an executable's signer or install source changes, or if a locally self-signed CLI appears, omnilane stops and asks a human operator to review `omnilane doctor` and approve in an interactive desktop terminal.

---

## What's new in v0.63.4

- **After upgrading, run `omnilane resign`:** the approved scoring-policy snapshot changed to `aa-v5.0.1-2026-11-18-v1`, adding 10 measured `gpt-6.2-astra` and `gpt-6.2-sol` rows; refresh host transport proof before dispatching (existing unchanged proofs carry over, while the 10 new `codex` rows require probing).
- **GPT-6.2 Astra and GPT-6.2 Sol (0.63.4):** `aa-v5.0.1-2026-11-18-v1` scores OpenAI `gpt-6.2-astra` at **62 / 62 / 60 / 57 / 46** (`max`/`xhigh`/`high`/`medium`/`low`, `$8/$40` per million input/output tokens) and `gpt-6.2-sol` at **57 / 56 / 55 / 53 / 41** (`$2/$10` per million tokens; both reject `reasoning.effort: "none"`), retaining all existing GPT-6 and GPT-6.1 rows.
- **Four lane heads upgraded and CI hardened (0.63.4):** `hardest-coding`, `long-context` and `consult` move their heads to `codex gpt-6.2-astra xhigh` (with Gemini 4 Carbon high/low staying #2/#3 in `hardest-coding`), and `bulk-mechanical` moves its head to `codex gpt-6.2-sol medium` (score 53, 3.1 min/task, `$405`), with non-max GPT-6.2 fallbacks added to `hard-judgment`, `taste-final`, `ui-draft` and `fast-agentic`; CI runs the Python matrix in parallel and requires real browser tests to execute (#202).
- Upgrade: `npm i -g omnilane@0.63.4`.

## What's new in v0.63.3

- **After upgrading, run `omnilane resign`:** the approved scoring-policy snapshot changed to `aa-v5.0.1-2026-11-17-v1`; refresh host transport proof before dispatching.
- **AA snapshot refresh (0.63.3):** Gemini 4 Argon Medium now has a measured score of 48 (raw 47.60), replacing its conservative bound of 50; Argon Low's explicit-only bound becomes 48. Carbon and Argon API prices drop 50% to `$2/$10` per million input/output tokens, and Hydrogen xhigh gains `mlcrOverall` 0.211.
- **Two lane chains updated (0.63.3):** Argon Medium is second in `ui-draft` and follows Hydrogen High in the `hardest-coding` Gemini tail. Lane heads stay unchanged; existing host-proof and caller-ceiling gates still apply.
- Upgrade: `npm i -g omnilane@0.63.3`.

## What's new in v0.63.2

- **Cancel and timeout cleanup now stops replacement helpers (0.63.2):** a helper that starts a replacement while handling TERM is rescanned by its exact job marker within a two-second window, then stopped by a final KILL that requires the same PID and start time. `reaped` counts distinct process identities and `remaining` is the last observation. No routing or policy change; no re-sign needed.
- **Interrupted cleanup status (0.63.2):** before cleanup, the supervisor records `reaped=unknown remaining=unknown`; if it is killed during cleanup, `status` retains `unknown` rather than a stale count, and `unknown` does not mean zero.
- Upgrade: `npm i -g omnilane@0.63.2`.

## What's new in v0.63.1

- **Antigravity Desktop identity provenance (0.63.1):** callers inside an Antigravity Desktop conversation are still identified from that conversation's latest persisted model row, now labelled "current-turn binding unverified" in `omnilane whoami` and dispatch output. Caller-context files record an `identity_source` block and are kept per conversation, so they never overwrite CLI contexts. No routing or policy change; no re-sign needed.
- Upgrade: `npm i -g omnilane@0.63.1`.

## What's new in v0.63.0

- **Explicit-only models (0.63.0):** `--vendor gemini --model gemini-pro-orchestrator-g1-pro` uses a proxy ceiling of **54 = max(Argon high 50, Hydrogen xhigh 54)**, not an AA measurement. Unscored lower efforts use the minimum scored higher-effort bound of the same vendor/model (Argon medium/low: 50). Neither kind enters lanes or value ranking; both require host transport proof, even for a human exemption. Snapshot `aa-v5.0.1-2026-11-13-v2` contains 75 measured rows plus 23 derived rows. See [design and limits](reports/aa-orchestrator-2026-11-13.md).
- **Full-lane AA v5.0.1 rerank (0.63.0):** all six value lanes (`hardest-coding`, `bulk-mechanical`, `hard-judgment`, `taste-final`, `ui-draft`, `long-context`) place the complete `scripts/aa_rebaseline.py value` chain first, followed by their remaining scored fallbacks in prior relative order; **`bulk-mechanical` moves its first choice from GPT-6.1 Sol (medium) to GPT-6.1 Sol (xhigh)**, `coding-overflow` removes unscored Kimi/Qwen/OpenCode rows, and `fast-agentic` keeps its order while AA v5.0.1 publishes no time-to-first-token. See [lane rerank report](reports/aa-lane-rerank-2026-11-13.md).
- **Antigravity Desktop caller identity:** inside an Antigravity Desktop conversation, `omnilane whoami` and `native-context` now read the caller's Gemini model from that conversation's local database (harness `antigravity-desktop`), so delegation no longer depends on a self-declared statement. Only measured, authority-eligible Gemini rows are accepted; non-Gemini models are refused, and the identity stays host-self-reported, like Codex's thread ID. Run `omnilane` as the only command of the tool call. Parsing is bounded and never echoes untrusted field text. See [`docs/native-executor.md`](native-executor.md).
- **After upgrading, run `omnilane resign` once on each host.** The score snapshot moves to `aa-v5.0.1-2026-11-13-v2`; the 75 measured rows and the runners are unchanged, so existing selector proofs carry over. The Orchestrator and the lower-effort bounded selectors are new and stay refused until this host proves them (`omnilane resign --vendor gemini`), even under the human-operator exemption.
- Re-sign probes keep `USER`/`LOGNAME`, fixing false not-logged-in results with Claude Code 2.1.323 and later.
- Upgrade: `npm i -g omnilane@0.63.0`.

## What's new in v0.62.0

- **After upgrading, run `omnilane resign` once on each host.** The score snapshot moves to `aa-v5.0.1-2026-11-13-v1`; unchanged selector proofs carry over, but its new Gemini 4 Carbon and Gemini 4 Hydrogen selectors and two changed runners (`run-openai-compat.sh`, `run-vote.sh`) need fresh host proof; on a host with Google AI Ultra, run `omnilane resign --vendor gemini`. Exit **60** means passing selectors were installed and the rest remain pending re-check.
- **Gemini 4 Carbon** (high 60, medium 58, low 54; Google AI Ultra in Antigravity) is scored: high, then low, lead `hardest-coding`, and medium leads `ui-draft`. **Gemini 4 Hydrogen** (xhigh 54, high 51, medium 41, low 27) is scored; Hydrogen high sits right after Argon high in every lane that lists Argon. Neither model is dispatched without transport proof, even under the human-operator exemption; lanes skip them until then, and so does `--vendor gemini` without `--model`: it passes over same-vendor rows this host has no proof for or that score above the caller's ceiling (one stderr line each) and checks the lane's next Gemini row, so `hardest-coding` and `ui-draft` reach Argon high instead of refusing. A pin never crosses to another vendor, and an explicit `--model` without proof is still refused.
- **Three-tier, lossless task transport.** Pure API vendors send the complete task and turn a provider context-length error into a one-line exit 2; file-capable workers receive a verified workdir file pointer above their byte limit; other targets refuse before creating job, thread or goal state. See `docs/task-transport.md`.
- The installer writes only a short routing block and replaces an existing marked block in place; `--dry-run` stays read-only.
- Codex `upstream_eof`/`upstream_error` connection cuts are classified separately from task failures (exit 75) and never resume automatically. The receipt prints the job's exact `omnilane jobs resume ID` command, which continues the same session with the recorded route and mode.
- Upgrade: `npm i -g omnilane@0.62.0`.

## What's new in v0.61.0

- **After upgrading, run `omnilane resign` once on each host.** Unchanged selector proofs carry over; new or changed selectors need verification. Exit **60** means passing selectors were installed and others remain pending re-check; inspect `omnilane doctor` and retry after the cause clears.
- The approved AA Intelligence Index **v5.0.1** snapshot adds **Claude Fable 5.2** (Claude Code **2.1.321+**) and makes it the first choice for `hardest-coding` and `hard-judgment`; `long-context` starts with GPT-6 Astra medium. Explicit native model/effort rows must also be scored in the new snapshot; remove withdrawn pairs from `native-rows.json` or use a supported inherited worker.
- First-time setup is `omnilane resign --init`. Refusals explain the next step in plain language; exit 20 has vendor-specific `attention` guidance, and doctor/overlay-health show carried-over versus new/unprobed rows.
- Re-signing keeps verified selectors usable during partial provider failures, bounds unattended pending retries, honors reset hints, and treats wrong-model findings as conclusive. A fully unauthenticated sweep stops after its first probe instead of repeating the same login failure.
- Upgrade: `npm i -g omnilane@0.61.0`.

## What's new in v0.60.1

- No `omnilane resign` is needed: the AA snapshot, policy file and routing lanes are unchanged. SKILL.md changed (how to run a background `jobs wait` from Claude Code), so redeploy the skill to every surface.
- Prompt truncation no longer splits UTF-8 characters: the head and tail cuts move to character boundaries, so a large Chinese task stays valid UTF-8. The marker now gives `original`, `cap` and `dropped` byte counts, and stderr warns when a prompt is truncated. Caps are unchanged.
- `jobs wait --json` explains that wait has no JSON mode and names the supported forms; a waiter stopped by SIGTERM, SIGHUP or SIGINT now says it was interrupted and that the job keeps running. Exit codes are unchanged.
- `jobs close` measures its wait for the exit receipt on the monotonic clock, so a system clock step no longer ends it early or stretches it.
- The origin policy reader owns its file descriptor explicitly: it closes it exactly once and a close error never hides the original failure.
- Upgrade: `npm i -g omnilane@0.60.1`.

## What's new in v0.60.0

- No `omnilane resign` is needed for this release itself: the AA snapshot and routing lanes are unchanged. Redeploy the skill so every surface reads the new SKILL.md.
- `jobs cancel` and whole-job `--job-timeout` also stop job processes that left the process group (for example through `setsid`), matched by the job's `OMNILANE_JOB_TOKEN` environment entry; `jobs --json status` reports `leftovers`. A dispatch started inside a job no longer carries that job's marker.
- Every JSON reader refuses nesting deeper than 256 levels with an explicit check, so Python 3.9 through 3.14 give the same answers; `aa_retry` no longer crashes on deep input.
- Runner fixes: the per-call watchdog keeps a child's own status unless it saw the child run past the deadline, Gemini (agy) calls are bounded by `--timeout`, and Grok stops retrying on exit 125.
- SKILL.md says local overrides win when inspecting lane candidates. CI pins ShellCheck 0.11.0 and tests Python 3.9, 3.12 and 3.14.
- Upgrade: `npm i -g omnilane@0.60.0`.

## What's new in v0.59.0

- After upgrading, run `omnilane resign` on every host because the AA snapshot has changed.
- AA snapshot `aa-v4.3.2-2026-10-28-v1` adds six scored Claude Opus/Sonnet 5.5 configurations hosted by Antigravity (136 scored rows total). Existing scores and routing lanes are unchanged; the new configurations require host-local probes.
- Jobs verify process identity and group membership before signalling, refuse unsafe cancellation, and report unknown state when `ps` is blocked. Older jobs without the new supervision metadata cannot be cancelled this way. Live close waits within its deadline; completion/removal races and exit-file publication are fixed.
- Workers prohibit nested delegation, preserve `task.txt`, and clean tracked prompt copies. Codex work jobs get private temporary directories inside the workdir and optional validated provider headers; live inbox handling and Bash 3.2 failure exits are fixed.
- `goal status` keeps completion times and result tails after inbox delivery; consumed records remain for 14 days instead of only the latest 200.
- Faster long-text JSON escaping preserves locale-dependent output. Fixes also cover Python 3.9/3.10 host configuration parsing, retry diagnostics, self-exec statistics, completion schema checks and re-signing login-error classification; see CHANGELOG for details.
- Source approvals preserve annotated signing identifiers, and team-wide approval prompts explain their scope. Native job readers no longer hold locks while printing results.
- Upgrade: `npm i -g omnilane@0.59.0`.

## What's new in v0.58.0

- After upgrading, every host must run `omnilane resign` because the AA snapshot has changed.
- AA snapshot `aa-v4.3.2-2026-10-27-v1` adds GPT-6.1 Terra with six scored efforts (130 scored rows in total). Terra joins selected lane fallback chains; existing scores and every lane's first choice stay unchanged.
- Fixes in refusal messages, Codex live sessions, caller identity, result normalization and the parsing of status and overlay files; see CHANGELOG for the list.
- Upgrade: `npm i -g omnilane@0.58.0`.

## What's new in v0.57.0

- After upgrading, run `omnilane native-context --install` once from a terminal on each host; when upgrading from 0.56.0, also run `omnilane resign` once from a GUI terminal because the AA snapshot has changed.
- `omnilane native-context --install` records the model each harness's own configuration starts with, so a caller that dispatch cannot identify (for example a read-only Codex sandbox) falls back to an inherited worker with no extra flags.
- A lane dispatch refused only because the caller's identity could not be read now falls back to the `--inherit` handoff when a `--native-context` file states the caller's model; it never guesses an identity.
- Every lane refusal prints a one-line `omnilane refusal:` summary and is stored as evidence under `$OMNILANE_HOME/refusals/`.
- `omnilane self-exec record` and `omnilane stats self-exec` track tasks the commander did itself after a stored refusal.
- `codex/gpt-5-4-mini` returns to the score table (no lane lists it); `routing.yaml` is unchanged.
- `omnilane resign` no longer reports working Claude selectors as `model-mismatch` when the advisor tool is enabled, and keeps a held vendor's failed probe output.
- Upgrade: `npm i -g omnilane@0.57.0`.

## What's new in v0.56.0

- When upgrading from 0.55.0, run `omnilane resign --vendor gemini` once from a GUI terminal because `run-gemini.sh` has changed.
- Gemini tasks are no longer silently truncated: inputs over 180,000 bytes on macOS and other non-Linux platforms, or 130,000 bytes on Linux, fail with rc=2 before agy starts while `task.txt` retains the full input.
- Quota preflight reroutes eligible lane dispatches when fresh Codex weekly usage reaches the default 90% threshold, while preserving explicit targets and existing thread continuations.
- Unknown model names now list registered aliases and suggest `omnilane list`.
- Live per-call timeouts count as success only after all turns complete, with usable final output and no pending input, later activity or forwarding failure remaining.
- Retire Grok 4.6 from routing and remove Gemini 3.6/3.7 Flash choices from configure.
- Fix live-close deadline handling and make close-deadline tests runnable independently in a clean checkout.
- Gemini advise can now read files outside the dispatch workdir, except private credential and session paths.
- Upgrade: `npm i -g omnilane@0.56.0`.

## What's new in v0.55.0

- When upgrading from 0.54.0, run `omnilane resign` once from a GUI terminal because the AA snapshot has changed.
- Gemini 4 Argon (High) joins the score table and lanes, immediately before Gemini 3.8 Flash; Antigravity-only hosts use it first while existing defaults and other model ordering stay unchanged.
- AA snapshot `aa-v4.3.2-2026-10-14-v1` was operator-approved on 2026-10-18; each host still needs its own transport proof.
- Fix the race between background-job timeout receipts and process exit; keep `which-bin` read-only without writing Python bytecode caches.
- Upgrade: `npm i -g omnilane@0.55.0`.

## What's new in v0.54.0

- Future registry snapshot updates automatically reuse verified rows whose request parameters and executable identities are unchanged; only new or changed rows need `omnilane resign`. This release keeps the 0.53.0 snapshot.
- Environment failures such as API errors, timeouts, login, quota or connectivity can be retried with `omnilane resign --vendor VENDOR`. Non-interactive runs wait 20 hours per failed row; interactive runs or `--retry-failed` retry immediately, without approving signer changes. Conclusive model/effort mismatches never auto-retry.
- Blocked dispatch names the vendor and row, gives the exact next command, and explains whether a GUI terminal is required.
- `omnilane doctor` and `omnilane doctor --json` list every unverified row with requested/observed identity, failure reason, probe time, evidence paths and next steps; damaged evidence includes backup restoration or fresh-probe guidance.
- `omnilane resign --daily` preserves nonzero failures and interrupted runs in private local status visible through `omnilane doctor`, even without Telegram. No scheduler is installed automatically.
- Upgrade: `npm i -g omnilane@0.54.0`. Upgrading from 0.53.0 does not require re-signing; upgrading from an earlier version still requires one run of `omnilane resign` from a GUI terminal.

## What's new in v0.53.0

- After upgrading, run `omnilane resign` on every host once, from a GUI terminal: the registry snapshot is now `aa-v4.3.2-2026-10-08-v1`. All dispatch is blocked with `transport overlay snapshot mismatch` until the overlay is re-signed.
- Claude Haiku 5.5 adds five scored rows: max 43, xhigh 41, high 38, medium 34 and low 29. Claude Sonnet 5.5 (low) returns at 36, bringing the table to 120 scored configurations. Haiku's model ID and effort levels are confirmed, but host transport remains unprobed.
- `taste-final` now starts with Claude Sonnet 5.5 (xhigh, 52). Haiku 5.5 joins lower-ceiling coding, bulk, triage and taste candidates; it is not promoted to `fast-agentic`.
- `resign` tests a fresh three-digit sum instead of a verbatim reply, locks out a concurrent re-sign with exit 50, and leaves no lock file behind on a missing or unreadable overlay (exit 40).
- Foreground Claude and Gemini dispatch runs single-shot, so a finished answer no longer waits for a resident session to time out with exit 124. Background dispatch keeps its resident session.
- `jobs close` waits the full 11 seconds; a repeated close signal during worker shutdown no longer kills it with exit 158.
- `jobs rm` and `jobs prune --apply` move jobs to a per-run trash directory under `${OMNILANE_TRASH_DIR:-~/.Trash}`, with a `manifest.tsv` of job IDs and original paths. Permanent deletion is left to the operator.
- Upgrade: `npm i -g omnilane@0.53.0`, then `omnilane resign`.

## What's new in v0.52.0

- After upgrading, run `omnilane resign` on every host once, from a GUI terminal: the registry snapshot is now `aa-v4.3.2-2026-10-02-v2` and the runner scripts changed, so dispatch refuses until the overlay is re-signed.
- The snapshot retires the three `gpt-5.4-mini` Codex rows (Codex rejects them on a ChatGPT account) and re-scores twelve GPT-6 Sol and Luna rows; `fast-agentic` puts GPT-6.1 Sol low ahead of GPT-6 Sol low.
- Operator-only `option.grok-macos-work: unconfined` lets single-shot Grok work run on macOS without isolation. It is off by default and every surface discloses it.
- `resign` keeps a vendor's verified mappings as `pending_recheck` when it cannot re-probe them, stops with exit 40 on a broken host configuration, and anchors the binary dispatch runs. `doctor` fails when dispatch resolves a different executable than the overlay pinned, and compares installed skill copies with the checkout.
- Jobs gain a `dead` state, `jobs close` waits up to 11 seconds, a live job closed by the idle cap keeps its result, and runner files are private from the start.
- CI runs the behaviour checks on macOS as well as Linux.
- Upgrade: `npm i -g omnilane@0.52.0`, then `omnilane resign`.

## What's new in v0.51.1

- After upgrading, run `omnilane resign` on every host once; a host that skipped probing a new model (for example Sonnet 5.5 after an ssh re-sign) now probes just those rows. Run it from a GUI terminal so the Claude, Gemini and Grok logins are reachable.
- `resign` treats a configuration that was never probed on this host as drift, even when no executable changed. `--check` lists those rows and exits 10. A probe that answered and failed is not repeated, and the signer check, `--approve` and `--trust-adhoc` are unchanged.
- An install that leaves rows unprobed now warns and names them.
- Upgrade: `npm i -g omnilane@0.51.1`, then `omnilane resign`.

## What's new in v0.51.0

- **Run `omnilane resign` once after upgrading.** The registry snapshot changes to
  `aa-v4.3.2-2026-09-30-v1`; the old transport overlay no longer loads, and every
  dispatch is refused until the re-sign.
- Claude Sonnet 5.5 and GPT-6.1 Sol are scored, and the lanes are re-ordered
  value-first on the 2026-09-30 AA capture.
- A Claude caller's identity now comes from its session transcript (current model
  and effort; the launch flags are the fallback; `OMNILANE_AA_CLAUDE_TRANSCRIPT=0`
  turns it off). A desktop session that changed model or effort mid-session, or a
  scheduled task started with `--model default`, is read correctly.
- Host-declared native rows: `$OMNILANE_HOME/native-rows.json` adds the model/effort
  pairs the host's sub-agent tool can run; `native-context --host-rows FILE` /
  `--no-host-rows`.
- Upgrade: `npm i -g omnilane@0.51.0`, then `omnilane resign`.

## What's new in v0.50.0

- **Run `omnilane resign` once after upgrading.** The registry snapshot changes to
  `aa-v4.3.2-2026-09-27-v1`.
- A registry refresh on the 2026-09-27 AA capture: every score is unchanged, AA
  re-measured speed, and no lane changes. GPT-6 Sol and Luna (medium) keep the speed
  figures AA withdrew on 2026-09-26, filled by the new `scripts/aa_rebaseline.py fill`.
- GPT-6 Sol and Luna are proven: the model ids `gpt-6-sol` and `gpt-6-luna` passed
  `resign` once the Codex quota reset.
- The version jumps from 0.47 to 0.50 as a milestone.
- Upgrade: `npm i -g omnilane@0.50.0`, then `omnilane resign`.

## What's new in v0.47.0

- **Run `omnilane resign` once after upgrading.** The registry snapshot changes
  to `aa-v4.3.2-2026-09-23-v2`; until the overlay is rebuilt a model caller is
  refused on every lane with `transport overlay snapshot mismatch`. GPT-6 Sol and
  Luna are proven only by a `resign` that reaches Codex; until then every chain
  serves the row behind them.
- **GPT-6 Sol and GPT-6 Luna join the registry** (Sol 48 at max down to 34 at
  low, Luna 37 down to 21), with configure catalog entries and the aliases
  `GPT-6 Sol` and `GPT-6 Luna`.
- **Every lane is ordered value-first.** For each caller ceiling a chain gives
  the cheapest row that is close to the best that ceiling can reach on the lane's
  own measurement. The quality-critical lanes trade only on near-ties; the
  throughput lanes use a wider band. No chain contains a max row any more.
  Astra xhigh now heads `hardest-coding`, Opus 5.5 medium heads
  `bulk-mechanical`, GPT-6 Luna high heads `triage` and GPT-6 Sol high heads
  `fast-agentic`. `scripts/aa_rebaseline.py value` shows the picks behind each
  chain.
- Upgrade: `npm i -g omnilane@0.47.0`, then `omnilane resign`.

## What's new in v0.46.0

- **Run `omnilane resign` once after upgrading.** The registry snapshot changes
  to `aa-v4.3.2-2026-09-23-v1` and the transport overlay is bound to it; until
  the overlay is rebuilt, a model caller is refused on every lane with
  `transport overlay snapshot mismatch`. Until `resign` has probed Opus 5.5 on a
  host, lanes skip its Opus 5.5 rows and serve the next candidate.
- **Claude Opus 5.5 joins the registry and the lanes** (58 at max, 56 xhigh, 54
  high, 51 medium, 42 low on AA v4.3.2), placed on each lane's own measurements.
  It leads `hardest-coding` and `ui-draft` at xhigh, and `hard-judgment` and
  `taste-final` at max, followed by its xhigh and high rows; max is in those two
  chains because it is clearly ahead of xhigh there, and stays out of
  `hardest-coding`, where it scores no higher. It is the Claude row in `consult`
  (xhigh) and the Claude fallback in `live-search` (medium). An Opus 5.5 medium
  controller has a ceiling of 51 and starts below the rows that head those
  chains. New alias `Opus 5.5`; `Opus` still means Opus 5. The figures are in
  `docs/model-capabilities-2026-09.md`.
- **Seven more AA rows are scored** (gpt-5.3-codex, gpt-5.5-instant,
  gemini-3.5-flash-lite, gpt-oss-120b and gpt-oss-20b) so that a caller running
  on one of them has a ceiling. None is placed in a lane.
- Upgrade: `npm i -g omnilane@0.46.0`, then `omnilane resign`.

## What's new in v0.45.0

- **Run `omnilane resign` once after upgrading.** The score registry moved to a
  new snapshot and the transport overlay is bound to it; until the overlay is
  rebuilt, a model caller is refused on every lane with
  `transport overlay snapshot mismatch`.
- **Scores follow Artificial Analysis Intelligence Index v4.3.2.** v4.2 and
  v4.3.2 are different scales with uneven gaps (Fable 5.1 max 57 → 53, Grok 4.6
  high 51 → 44, Sol high 48 → 42), so every row was re-scored rather than one
  added. Ceilings move with it: Fable 5.1 max, Fable 5.1 xhigh and Astra max now
  tie at 53, and a mid-effort controller that reached nothing in `hard-judgment`
  before now does. `scripts/aa_rebaseline.py` rebuilds the registry from a saved
  AA extract, so the next index revision is a re-run.
- **The lane table is rewritten, not patched.** Each lane now names the
  measurements that match its kind of work and lists candidates best-first on
  them: hard terminal coding (Terminal-Bench 4.0, the coding benchmark the
  frontier has not saturated) for `hardest-coding`, expert-level reasoning and
  graded analytical quality for `hard-judgment`, graded document presentation for
  `taste-final`, automation accuracy per minute for `fast-agentic`, the harder
  long-context benchmark for `long-context`, visual understanding for `ui-draft`.
  Eight lanes change their first choice: Astra (xhigh) leads `hardest-coding`,
  Astra (low) leads `bulk-mechanical` and `fast-agentic`, Astra (high) leads
  `ui-draft`, Opus 5 (max) leads `taste-final`, Opus 5 (high) leads
  `long-context`, and Grok 4.7 leads `coding-overflow` as well as `live-search`.
  Every chain also steps down through the score range, so whatever a
  controller's ceiling, the first candidate it can reach is the best one it can
  reach. Fable max and Astra max are in no chain: xhigh is level or ahead for
  markedly less. The figures are in `docs/model-capabilities-2026-09.md`.
- **Grok 4.7 joins every lane Grok serves**, ahead of Grok 4.6, which stays
  behind it: a lane skips a candidate this host has not proven, so 4.6 keeps
  serving until `resign` has probed 4.7. With `--vendor grok` there is no
  fall-through; until then ask for `--model grok-4.6`.
- **A dead fallback fixed.** `claude claude-sonnet-5 high` could never be
  dispatched under the old registry; it now resolves once probed.
- Upgrade: `npm i -g omnilane@0.45.0`, then `omnilane resign`. For Grok 4.7 the
  `grok` CLI must be logged in when you re-sign.

## What's new in v0.44.0

- **A CLI you patch yourself is re-signed unattended too.** If a local step
  re-signs a vendor CLI adhoc after every update (a post-update patch, for
  instance), the signer check used to hold every such update for `--approve`.
  Run `omnilane resign --trust-adhoc VENDOR` once per vendor and an adhoc update
  in the same install directory now goes through the daily `omnilane resign`
  like a same-signer one. An unsigned executable, an adhoc one in another
  directory, and every other vendor still stop for you. The trust is recorded
  on the overlay, survives later re-signs of any vendor, and is an operator
  action a model never runs. Works for all four vendors.
- **An expired login says "log in", not "retry later".** `Failed to
  authenticate`, `OAuth session expired`, `Invalid API key`, `Unauthorized` and
  `401` now mark the vendor unprobeable, and the held-vendor message tells you
  to log in first.
- Upgrade: `npm i -g omnilane@0.44.0`. If you are coming from 0.42.x, run
  `omnilane resign --record-signers` once as well (see the 0.43.0 notes).

## What's new in v0.43.1

Install this rather than 0.43.0. In 0.43.0, `build_overlay.py` and `probe.py`
failed to import on Python 3.9, which broke the first-install overlay build and
`omnilane resign` on that version. Nothing else changed; everything in the 0.43.0
notes below applies. Upgrade: `npm i -g omnilane@0.43.1`, then once:
`omnilane resign --record-signers`.

## What's new in v0.43.0

In ten days 0.42.x refused every model caller four times, each time over a fact
omnilane does not control: a renamed launcher, a runner script changed without a
re-sign, four vendor CLIs updating themselves in one week, and a Codex automation
that records no effort. Each became "nothing can be dispatched". This release
turns each into a narrower, explained outcome, and repairs the common one itself.

- **Vendor CLI updated? `omnilane resign`.** It finds what changed, re-probes only
  that vendor, checks the result, swaps it in, confirms with one real dispatch,
  and restores the old overlay if that fails. It re-signs **unattended** only when
  the new executable carries the same code-signing team and sits in the same
  place; anything else stops with the exact `--approve` command for you. Run
  `omnilane resign --record-signers` once, schedule `omnilane resign` daily, and
  updates stop being your problem. Verified on a real Codex self-update
  (0.155.0 → 0.155.1): no approval, every mapping kept, exit 0.
- **A refusal tells the model what to do.** Every refused dispatch now carries
  `failed_gate`, `reason`, `next_command`, `required_caller_effort`, and
  `eligible_lanes` — the lanes that caller *can* reach right now.
- **No recorded effort narrows instead of refusing.** A Codex heartbeat
  automation is held to its model's lowest score rather than being refused on
  every lane. Cheap lanes keep working; expensive ones say which effort is needed.
- **The assistant's own sub-agents.** `omnilane native-context` writes the
  capability file that used to be hand-made, and `omnilane route --inherit` plans
  a worker that is a copy of the caller: no external CLI, no overlay, works even
  when the caller cannot be identified, and is honestly marked as *not* the
  lane's target model. Run end to end in Claude Code and Codex desktop.
- **Codex: one omnilane command per tool call.** `omnilane whoami; echo $?`
  cannot be identified, `omnilane whoami` alone can. The refusal now says so.
- **Doctor sees a CLI that moved** beside its old file, and warns, with the
  steps, when no overlay exists at all.
- **Rewritten skill and tutorial.** The skill is now a five-step procedure a
  model follows; this README walks through letting an assistant drive omnilane.
- **Limits.** Unattended re-signing relies on macOS code signatures; on Linux, and
  for any unsigned or locally patched CLI, every update asks for `--approve`.
  `--inherit` has not been run inside Grok Build, and Antigravity exposes no
  sub-agent tool. Full detail: [CHANGELOG](../CHANGELOG.md).
- **Upgrade.** `npm i -g omnilane@0.43.0`, then once: `omnilane resign --record-signers`.

## What's new in v0.42.9

- **Codex desktop behind a launcher.** When ChatGPT.app starts its app-server
  through codex-profile-switch, the process is named `codex-modified`, and 0.42.8
  walked past it looking for one named `codex`, so every dispatch from such a
  thread was refused with `missing-caller-context`. The name is now recognised;
  the launcher's sibling `codex-code-mode-host` is still not treated as a CLI.
- **Accepted on a real desktop thread.** On 2026-09-13 `whoami` exited 0 from a
  Codex desktop thread running through the launcher, reporting
  `codex/gpt-5-6-sol-medium (score 46)` read from the `codex-modified` process.
- **Upgrade.** Run `npm i -g omnilane@0.42.9`.

## What's new in v0.42.8

- **Codex current-turn identity.** `app-server` always ignores startup model and
  effort defaults. Other Codex launches keep explicit `-m` / `--model` or
  `-c model=...` / `--config` selectors (TOML model overrides require Python 3.11+);
  no model, including profile-only launches, uses the rollout path.
- **Bound, fail-closed evidence.** The current process environment and the codex
  direct-child initial environment must carry the same UUID-shaped
  `CODEX_THREAD_ID`. The rollout is looked up under `$CODEX_HOME/sessions`
  (default `~/.codex`) as `rollout-*-<thread>.jsonl` and, after a resume,
  `rollout-*-<thread>_<session>.jsonl`; the most recently written match is read
  and its `session_meta.id` must match. Its latest `turn_context` needs model,
  effort and turn id; a later `task_complete`, `turn_complete` (read alias) or
  `turn_aborted` carrying that same turn id refuses stale identity, and the
  refusal names both turn ids and how long ago the rollout was written. No config,
  model-list, archive or other-session fallback; JSONL is streamed and message
  content is never included in diagnostics. `whoami` reports thread and turn ids.
- **Codex sandbox refusal.** Ancestor lookup still runs first. If it fails under
  `CODEX_SANDBOX=seatbelt`, `whoami` explains that process inspection,
  `~/.omnilane` writes and networking require rerunning outside the sandbox.
- **Hermetic tests.** The suite no longer inherits `OMNILANE_AA_*` from a
  dispatching worker, where the authorizer identity and the overlay hash pin used
  to outrank each fixture's own human exemption and fail six tests.
- **Compatibility.** Other vendors, explicit/inherited caller identity and human
  assertion precedence are unchanged. `OMNILANE_AA_CALLER_FROM_PROCESS=0` disables
  both argv and rollout reading.
- **Accepted on a real desktop thread.** On 2026-09-12 `whoami` and
  `dispatch.sh --dry-run` both exited 0 from the Codex desktop app — in a fresh
  thread and in a resumed one whose original rollout had stopped the day before,
  reporting `codex/gpt-6-astra-xhigh (score 54)` and `"allowed":true`.
- **Upgrade.** Run `npm i -g omnilane@0.42.8`.

## What's new in v0.42.7

- **A model session no longer needs an identity file to dispatch.** When no `--caller-context` is given, dispatch walks up the process tree to the nearest vendor CLI and reads the model and effort it was launched with. Sessions outside the omnilane checkout used to stop on `missing-caller-context` and hand the question back to the operator; three did so on 2026-09-08 and 2026-09-10.
- **`omnilane whoami`** prints that identity as a caller-context file, or says exactly why it cannot — a missing `--effort`, a model alias, or a Claude effort whose only scored row is non-reasoning. It never guesses.
- **Harder to overstate than a hand-written file.** The gate checks a caller-context file's shape, not whether it matches the model actually running. Launch flags are set by the harness, not the model, and each session is held to its own: the same model at `high` and at `max` gets ceilings 52 and 54.
- **Explicit still wins.** A `--caller-context` file, the context a worker inherits, and `--operator-asserted-human` all take precedence. `OMNILANE_AA_CALLER_FROM_PROCESS=0` restores the file-only contract.
- **The refusal names the way out.** `missing-caller-context` and the retry refusal now point to `omnilane whoami` instead of offering a model two options it cannot take.
- **`omnilane --version` is right again.** The 0.42.6 release left `VERSION` at 0.42.5.
- **Upgrade.** After npm publication, run `npm i -g omnilane@0.42.7`. Existing repo-symlink installations can update their checkout and verify `omnilane --version` without rerunning installation.

## What's new in v0.42.6

- **A verified mapping now says how it was verified.** Each overlay mapping carries an `evidence_tier`: `billed-model` when the provider named the model it charged for (Claude, grok), `client-echo` when the CLI recorded the model it asked for (codex, agy), `selector-only` when the CLI accepted the selector and said nothing more. `client-echo` is the CLI's copy of your order; `billed-model` is the provider's receipt.
- **Reported, never enforced.** Dispatch still turns on `runtime_verified` alone, so a weaker tier never refuses a lane that used to run. A test asserts every decision is unchanged under all three tiers.
- **The tier follows the evidence, not the vendor.** A sweep predating this release re-judges as `selector-only`, and a CLI that begins reporting a billed model is promoted with no code change.
- **`omnilane doctor` shows the spread** and names the vendors worth re-probing.
- **Overlay evidence anchors the binary that runs.** Paths were written into `build_overlay.py` and drifted out of use silently — the live overlay hashed claude `2.1.263` while every dispatch ran `2.1.266`. Core evidence now resolves the executable the runners resolve.
- **Three dead lanes found.** `gpt-5.4-mini` passed its probe on 2026-09-07 and now returns HTTP 400 — "not supported when using Codex with a ChatGPT account". A signed overlay never notices a lane dying upstream; the re-probe did. Those three configurations move to `unproven[]` with that reason attached, leaving 46 mappings. Snapshot `aa-v4.3.2-2026-10-02-v2` now retires all three rows to `unknown_configs`, without authority, and removes the configure alias and probe candidates. Every other score and ordering is unchanged (117 -> 114 scored, Codex 57 -> 54). Every host must run `omnilane resign` because the snapshot id changed; see `docs/reports/aa-rebaseline-2026-10-02-v2.md`.
- **Upgrade.** After npm publication, run `npm i -g omnilane@0.42.6`. Existing repo-symlink installations can update their checkout and verify `omnilane --version` without rerunning installation.

## What's new in v0.42.5

- **One CLI upgrade no longer refuses every vendor.** Overlay evidence entries take a `vendor` tag; a tagged entry whose hash drifts or whose file has disappeared degrades only that vendor to `unknown-target-runtime`. Untagged evidence stays globally fail-closed.
- **`omnilane doctor` loads the overlay.** A new `transport-overlay` check names the offending file and vendor on failure and reports per-vendor verified counts on success — an all-green doctor could previously coexist with a gate refusing every dispatch.
- **Probes record a verdict.** `probe.py` judges Claude responses on the billed `modelUsage` and fails a run where the CLI silently substituted the default effort for an unknown `--effort`. `build_overlay.py` refuses to sign a non-passing probe and records it in the overlay's `unproven[]` instead of dropping it silently.
- **Rebuild tooling is versioned.** `build_overlay.py` and `probe.py` live in `scripts/lib/` and take `--root`.
- **Upgrade.** After npm publication, run `npm i -g omnilane@0.42.5`. Existing repo-symlink installations can update their checkout and verify `omnilane --version` without rerunning installation.

## What's new in v0.42.4

- **The quickstart actually runs now.** `omnilane route` needs to know who is asking; the 60-second start omitted that, so a fresh install hit `missing-caller-context` with no guidance. It now asserts the human operator once with `OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1`, and explains what a model caller passes instead.
- **Command reference.** The `dispatch.sh` synopsis shows `[--caller-context FILE | --operator-asserted-human]`.

## What's new in v0.42.3

- **Documentation only.** No routing, scoring, gate, or runner behaviour changes.
- **`--caller-context` is in the quick reference.** The dispatch command signature now shows it, and states that a model caller without it is refused with `missing-caller-context` before a job exists.
- **A worked caller-context example.** The frozen exact-AA downward gate section gains a complete JSON example, and says to build the file before the first dispatch rather than after a refusal.
- **Find your own effort instead of guessing.** When a harness names a model but no effort, read the exact flags from the launching process by walking your own ancestor chain; match the chain rather than the first same-named process on the host. Declaring the lowest-scoring row is the fallback, not the first move, because an unnecessarily low ceiling silently closes lanes.
- **Two refusal codes, two fixes.** `missing-caller-context` means no file was passed; `runtime-mapping-unverified` means the target lacks a proven host-local selector, which is fixed by a `--transport-overlay` entry backed by real evidence and never by editing the frozen registry.
- **Upgrade.** After npm publication, run `npm i -g omnilane@0.42.3`. Existing repo-symlink installations can update their checkout and verify `omnilane --version` without rerunning installation.

## What's new in v0.42.2

- **Grok effort reaches the CLI.** Explicit `low`, `medium`, `high`, and `xhigh` selections are passed with `--reasoning-effort`; Grok 4.6 default routes now select `high`.
- **Evidence-backed local mapping.** A host-local overlay proves the exact CLI selector contract without changing frozen AA scores or the approved registry SHA. Missing or incorrect mappings still deny dispatch; explicit effort on live ACP remains blocked until that surface is verified.
- **Upgrade.** After npm publication, run `npm i -g omnilane@0.42.2`. Existing repo-symlink installations can update their checkout and verify `omnilane --version` without rerunning installation.

## What's new in v0.42.1

- **CI fixture repair.** Full Python discovery now gives legacy routing and Grok-readiness fixtures an explicit synthetic-human caller, while production missing-identity denial, the approved registry SHA, downward score checks, retry lineage, and skip assertions remain unchanged.
- **Portable lineage evidence.** The encoded-effort Gemini spy uses a portable Python interpreter selector and verifies the exact `--model gemini-3.8-flash-high` pair. AA coverage remains 78 scored targets, one scored reference-only entry, and 10 unknown configurations.
- **Patch upgrade.** After npm publication, run `npm i -g omnilane@0.42.1`. For an existing repo-symlink installation, update the checkout and run `omnilane --version`; do not rerun `./install.sh` unless deliberately rewiring integrations. GitHub release and npm publication remain separate.

## What's new in v0.42.0

- **Native-first execution.** Routing and execution are separate: `--executor auto` uses a caller-owned native agent only when the host supplies an exact compatible capability context, and otherwise keeps the same vendor/model/effort on the CLI path. A native handoff is pending work, not a completed job; the caller executes it and records verified completion separately.
- **Frozen exact-AA downward delegation.** The checked-in AA v4.2 policy gates every provider attempt against the current caller and inherited ceiling, carries an exact child context, and revalidates retries without inheriting a model's earlier human exemption. Its 78 scored configurations are policy inputs, not a claim that all 78 are runnable.
- **Explicit native reuse.** Reusing an existing Codex agent requires caller-observed idle state, preserved-context consent, and an exact runtime match; capacity exhaustion never silently changes a new-agent request into reuse. Completion is caller-attested evidence, not independent certification of upstream model identity or a cold-start guarantee.
- **Codex completion wakeup.** `scripts/completion-wakeup.py` binds a run to a controller thread and job allowlist, records scheduler registration, polls terminal events, and separates delivery from acceptance before closing. This is scheduled heartbeat polling, not instant push; without a supported callback the controller keeps waiting directly.
- **Package and upgrade.** The npm tarball now carries the AA policy, native/AA/wakeup helpers, and both public protocol documents. After npm publication, run `npm i -g omnilane@0.42.0`. Existing repo-symlink installations only need the checkout updated to the released revision and `omnilane --version` verified; review `./install.sh` only for first installation or required rewiring. A GitHub release alone does not establish npm availability.

## What's new in v0.41.1

- **Astra defaults to xhigh.** In `hardest-coding` and `hard-judgment`, Astra now defaults to `xhigh`; explicitly select `--vendor codex --effort max` when needed. Provider order and other model efforts are unchanged. This is not a claim of measured CLI subscription-quota savings.

- **Python 3.9 compatibility.** Agy workspace-policy staging and cleanup now use `Path.lstat()` without weakening symlink, inode, or concurrent-replacement protections.
- **Isolated CI fixture.** Strict doctor acceptance now supplies explicit plugin-enabled and directory-marketplace settings; missing, disabled, or mismatched settings still fail.
- **Portable offline CI fixtures.** Tests no longer depend on the operator HOME, use portable permission-mode checks, and verify Linux/macOS live restrictions for the actual platform.
- **Gemini threads on Bash 3.2.** Empty thread-argument expansion is guarded while preserving `set -u`, populated resume arguments, and existing mode and permission policies.
- **Bounded Codex live close.** FIFO backpressure and partial writes preserve byte ordering and unsent suffixes for the bounded close drain. If the runner exits before forwarding accepted queued input, that input is retained and the failure is reported rather than silently discarded. Other providers keep their existing forwarding paths.
- **Upgrade after npm publication.** Run `npm i -g omnilane@0.41.1`, or update your checkout and rerun `./install.sh`. npm publication is handled separately; a GitHub release does not establish npm availability.

## What's new in v0.40.0

- **Distinct modes and repaired Grok web access.** Advise is read-only with supported native search, work confines edits to explicit `--workdir` with agent-tool networking off, and sysops explicitly opts into full access. Grok's full single-shot `plain` advise path now has real search/fetch and denied-write evidence; macOS work and restricted live remain gated.
- **Explicit Codex and Grok live sessions.** `--background --live` enables follow-up prompts and explicit close for Codex work jobs and Grok sysops jobs; automatic Codex/Grok dispatch stays single-shot, while Claude/Gemini keep their existing auto-live behavior. Grok advise rejects `--live` because its ACP surface does not enforce a read-only boundary.
- **Bounded, observable shutdown.** EOF-aware capability probes, immutable per-job worker snapshots, interpreter/SHA provenance, close deadlines, and process-group cleanup keep stalled or killed live jobs bounded without claiming OS sandbox isolation.
- **Completion and idle fixes.** Completion delivery tolerates truncated UTF-8 tails, terminal state comes from durable exit records, and idle tracking advances on completed result events rather than arbitrary stream traffic.
- **AA-informed model coverage.** The 12-lane defaults now cover Fable 5.1, GPT-6 Astra, and Gemini 3.8 Flash while retaining existing vendors and explicit model overrides. A dated AA v4.2 coverage snapshot documents 643 leaderboard configurations; catalog presence is not a runtime capability guarantee.
- **Upgrade.** Run `npm i -g omnilane@0.40.0`, or update your checkout and rerun `./install.sh`.

## What's new in v0.33.0

- **Four-vendor threaded dispatch.** `--thread NAME` continues pinned Claude,
  Codex, Grok, or Gemini conversations across foreground or background
  single-shot jobs; direct-API vendors, `exec`, live mode, and pin mismatches
  stop with visible exit-2 notices.
- **Thread inspection.** `jobs.sh threads`, `threads show NAME`, and
  `threads rm NAME` list, inspect, or remove local thread state.

## What's new in v0.32.0

- **Full 2026-09 routing re-evaluation.** Fable 5.1 and Gemini 3.7 Flash enter the defaults, backed by the dated Artificial Analysis snapshot.
- **Catalogs match live CLI surfaces.** Fable 5.1 is added and retired Gemini 3.5 Flash rows are removed.
- **Opus 5 remains available.** It stays in `long-context` and can override any lane through `routing.local.yaml`.

## What's new in v0.31.0

- **Unlimited goal budgets by default.** `budget_jobs` and `budget_seconds` now persist as JSON `null` and render as `unlimited`; the previous implicit 8-job and 900-second caps are gone. Use `--budget-jobs N` or `--budget-seconds S` to opt in to a hard cap. The repeat-failure fuse remains enabled by default.
- **Pipe-safe goal status.** `omnilane goal status` now exits 0 when its consumer closes the pipe early instead of raising `BrokenPipeError`, so `| head` and `| grep -q` work under `pipefail`.

## What's new in v0.30.0

- **Goal ledger.** `omnilane goal open` creates a goal ledger with unlimited default budgets; `goal dispatch` gates each job on caller-supplied job or wall-clock caps and the always-on repeat-failure fuse. `goal note` preserves the caller's narrative, `goal status` shows budgets and per-job records, and `goal close` writes `goals/<id>/report.md`.
- **Caller owns the loop.** The session or person that opened the goal chooses, dispatches, reviews, and closes the work; omnilane does not run a built-in planning model.
- **Doctor coverage.** `omnilane doctor` now checks the goal-orchestrator surface.

## What's new in v0.21.0

- **Explicit session mode.** Use `dispatch --live` to require a resident session or `--single-shot` to force a one-shot job. `--live` fails immediately for incompatible vendors and lists the live-capable choices.
- **Gemini joins the live mailbox.** Gemini can now run a resident live job through the `agy` stream protocol alongside Claude.
- **Idle cap for live jobs.** `--idle-timeout N` automatically closes an untended live session and preserves the close reason and timeout in `meta.json`.

## What's new in v0.20.0

- **Foreman completion inbox.** Finished background dispatches write a private
  completion record, and the bundled Claude Code plugin delivers matching
  records into the foreman's next prompt. The output tail is injection-hardened:
  control characters and `U+2028`/`U+2029` are removed, and worker output is
  framed as indented data.
- **Installable Claude Code plugin.** `.claude-plugin/marketplace.json` uses a
  self-referencing source, and the published npm tarball includes `hooks/`,
  `skills/`, and `.claude-plugin/`.
- **Claude live mailbox.** Resident background Claude jobs can receive messages
  while they run and record `events.jsonl`. For operations, see
  [📬 Live mailbox](../README.md#-live-mailbox); other vendors explicitly fall back to
  single-shot mode with a `stderr` and `mode-notice.txt` notice, and
  `jobs.sh wait` ends with `done exit=N`.
- **Foreman session identity.** The `SessionStart` hook binds a Claude
  `session_id` to a PID plus start time, making PID reuse safe. Dispatch walks
  its ancestors to stamp `foreman_session` into `meta.json` and completion
  records; the inbox prefers a session match and falls back to `workdir` for
  legacy records, so two foremen in one repository do not take each other's
  notices.

## What's new in v0.15.0

- **Streaming Codex progress evidence** — `codex exec --json` now streams JSONL
  events into `out.txt.progress.log`, so a timeout still records its last known
  step. `out.txt` and the Jobs display remain unchanged.
- **Evidence-led timeout diagnostics** — timeouts now state that they do not
  identify the cause, list a three-step check, and clarify that an empty
  progress log does not prove Codex made no progress.
- **Direct rollout recovery path** — timeout output now prints the absolute path
  to the matching `rollout-*.jsonl`, found from the first progress event's
  `thread_id`, so the interrupted conversation history can be inspected.

## What's new in v0.14.0

- **Evidence-based routing recommendations** — `jobs recommend` and MCP
  `jobs_recommend` rank vendors from completed public job metadata, enforce a
  minimum sample gate, and never change routing automatically.
- **Opt-in live capability probes** — `doctor --probe V` and MCP
  `provider_probe` distinguish an installed CLI from a working provider call.
  Default doctor remains offline; probe reports never include response bodies.
- **Search, filter, and export Live Board history** — search and state filters
  cover the latest 50 jobs, while **Export visible** downloads only filtered
  public metadata.
- **Repeatable quality/cost benchmark** — `omnilane benchmark` ships a fixed
  workload suite, defaults to provider-free dry-run, and requires `--run` for
  actual calls. Cost estimates use only explicit `--cost-per-call` values.
- **Strict installation acceptance** — CI runs isolated
  `omnilane doctor --strict --json`, catching incomplete runtime wiring without
  contacting providers.

## What's new in v0.13.0

- **`long-context` is ordered on AA-LCR** — Artificial Analysis's long-context
  reasoning benchmark, which scores exactly this lane's work. Gemini 3.1 Pro
  leads both fallbacks there, so its first place is now positively justified
  rather than merely unrevisited.
- **The lane's old advice was backwards and is gone.** It used to send
  multi-hop synthesis to the Claude candidate on second-hand figures for a
  prior model generation; on first-party current-generation data Claude is the
  weakest of the three shipped candidates. The fallbacks swapped, so GPT-5.6
  Sol (high) now precedes Claude Opus 5 (high).
- **`release-audit --require-tag` flags tags with no GitHub release.** It warns
  rather than fails, skips when `gh` is absent or offline so the audit still
  runs in CI, and looks only at recent tags.
- **Scope note:** AA-LCR runs on 10k-100k-token documents, so it settles
  synthesis across long documents and nothing at a full 1M. GPT-5.6 Luna tops
  that table far more cheaply and was deliberately *not* promoted, because this
  lane exists for the 1M sweep the benchmark does not reach.

## What's new in v0.12.0

These are historical release notes. The current three-mode contract is defined in [Modes](../README.md#-modes), including the separate full-access sysops policy in 0.40.0.

- **`hardest-coding` drops Sol from `max` to `xhigh`** — on AA's per-effort
  Coding Index, Sol at xhigh outscores Sol at max and every Claude tier while
  costing about a third less. Past xhigh, effort buys overthinking rather than
  accuracy on this workload.
- **`fast-agentic` leads with GPT-5.6 Luna**, Gemini 3.6 Flash second. Luna
  leads Flash on AA's Agentic Index by a wide margin and, after OpenAI's
  2026-07-30 reprice, costs a fraction as much per task. Flash keeps only a
  throughput edge — put it back in front locally if your loops are
  latency-bound.
- **Lane comments no longer carry numbers.** `routing.yaml` now states why each
  ordering holds; every score, price and throughput figure lives in
  `docs/model-capabilities-2026-09.md` with its retrieval date, so a stale
  figure never requires a routing-table edit.
- **A value profile** in `routing.local.yaml.example` trades about one
  Intelligence Index point for 30-40% off the cost per task.
- **New `--mode sysops`** — `work` without the vendor sandbox, for service
  operations the sandbox denies. It gives the worker full machine access, so it
  is a per-dispatch flag only and can never be a lane default.
- **Refreshed pricing and benchmark data** for the 2026-07-30 OpenAI reprice,
  and documented that AA's Coding Index is *not* the Coding Agent Index — they
  share no components and their numbers collide.

## What's new in v0.11.0

- **The Live Board reads in five languages** — English, Japanese, Korean,
  Traditional Chinese and Simplified Chinese. It follows the browser languages
  on first load, the switcher in the header overrides that, and the choice is
  remembered locally. Headings, the search placeholder, filter buttons, empty
  and error states, content markers and the `aria-label` attributes screen
  readers announce are all covered, and `<html lang>` follows the selection.
- **Job states are translated without breaking anything that reads them** — the
  `state-` CSS classes keep the raw value so status colours are unchanged, and
  the search index holds both spellings, so `running` and its translation match
  the same job.
- **No routing changes.** Dispatch behaviour is identical to v0.10.4.

## What's new in v0.10.4

- **`long-context` no longer points multi-hop work at the wrong model** — the
  lane called itself long-document *synthesis* while shipping Gemini first, but
  published multi-needle scores at 1M favour Claude by roughly threefold while
  Gemini leads single-needle retrieval. The lane now describes retrieval and
  volume sweeps and names the Claude candidate for integration work. Ordering is
  unchanged; the evidence is secondary and covers prior model generations.
- **The Coding Agent Index is no longer quoted as a number** — the same model
  reads 80, 78 or 67 depending on index version and harness. It is now cited for
  ordering only, with every observed value and its provenance recorded.
- **`taste-final` has writing evidence behind it** — previously ordered from
  general and agentic indexes that do not measure prose. Added EQ-Bench Creative
  Writing v3, EQ-Bench Longform, and the Lech Mazur benchmark, read from the
  publishers.
- **Per-effort cost and throughput** added to the model notes, showing why the
  defaults use `xhigh`: it reaches the same index score as `max` for 30-53% less
  per task.

## What's new in v0.10.3

- **Restructured READMEs in all five languages** — the reader now meets a plain
  "what is this and why would I want it" section first, version history is
  consolidated at the bottom instead of interrupting the introduction, and a new
  FAQ answers the questions that kept coming up: do I need every subscription,
  where does my code go, why is Fable 5 not in the table, why `xhigh` and not
  `max`, what happens when a CLI is missing, can a worker edit files.
- **Fixed: plugin manifests advertised a stale version** — `plugin.json` and
  `.claude-plugin/plugin.json` still reported `0.10.0` after the 0.10.1 and
  0.10.2 releases, so plugin installs showed the wrong version.
- **Fixed: `routing.local.yaml.example` shipped retired models** — the starter
  profiles still pointed at `claude-opus-4-8` and Gemini 3.5 Flash; they now use
  Claude Opus 5 (with lane-appropriate effort) and Gemini 3.6 Flash.
- **Corrected the Intelligence Index figures** in
  `docs/model-capabilities-2026-09.md` against the Artificial Analysis source
  (index points, not percentages), added the AA-Briefcase / GDPval-AA v2
  comparison, and recorded the two results that cut against the defaults:
  Fable 5's lead on factual knowledge and Sol's lead on presentation quality.

## What's new in v0.10.2

- **Claude effort on `hardest-coding` and `hard-judgment` moved from `max` to
  `xhigh`**, matching Anthropic's documented guidance for Claude Opus 5: start
  at `xhigh` for coding and agentic work, keep `high` as the floor for other
  intelligence-sensitive work, and reserve `max` for cases where correctness
  outweighs cost. Raise it back per lane with
  `omnilane configure set <lane> "<spec>"`.
- **Fixed two dead CHANGELOG compare links** that pointed at a `v0.10.0` tag
  which was never published.

## What's new in v0.10.1

- **`claude-opus-5` joins the default table** as first choice for
  `hard-judgment` and `taste-final`, plus a fallback for the hardest coding work.
- **`omnilane configure` covers all 13 providers** with 106 selectable model
  entries — current native catalogs for Codex, Claude Code, Grok Build and
  Antigravity, plus verified OpenRouter/OpenCode shortcuts. Custom model IDs
  remain available through `c`.

## What's new in v0.10.0

- **Gemini 3.6 Flash defaults** — the gemini candidates in `fast-agentic`,
  `triage`, and `bulk-mechanical` (and the `Gemini Flash` alias) now run
  Gemini 3.6 Flash: fewer output tokens, a lower output price, and the fastest
  output speed measured by Artificial Analysis.
- **Evidence re-audit** — routing comments, model capability notes, and the
  Gemini price table refreshed against official sources.

## What's new in v0.9.1

- **Fix:** `configure set` no longer deletes hand-written comments from
  `routing.local.yaml` — it rewrites only its own stamp header and the lane
  being replaced.

## What's new in v0.9.0

- **Five OpenAI-compatible direct-API vendors** — `deepseek`, `zai` (GLM),
  `mistral`, `groq`, and `cerebras` join `openrouter` as CLI-free lanes (curl +
  a `<VENDOR>_API_KEY`). A one-line `lib/common.sh` registry entry adds each;
  see [`docs/model-capabilities-2026-09.md`](model-capabilities-2026-09.md).
- **Fish shell completion** — `omnilane completion fish | source`.

## What's new in v0.8.3

- **MCP server** — `omnilane mcp` starts a zero-dependency stdio MCP server,
  so any MCP-capable host (Claude Code, Codex, Gemini CLI, Cursor, OpenCode…)
  can discover and call omnilane without installing the skill: tools `route`,
  `jobs_status`, `jobs_result`, and `list_lanes`. `route` defaults to
  read-only advise mode; work mode requires an explicit workdir.

## What's new in v0.8.2

- **`openrouter` vendor** — dispatch straight to the OpenRouter API with
  nothing but `curl` and an `OPENROUTER_API_KEY`: hundreds of hosted models
  become reachable from any omnilane install, no coding-agent CLI required.
  Advise/consult only (it cannot edit files; work mode fails with guidance)
  and the model slug is mandatory, e.g.
  `dispatch.sh --vendor openrouter --model anthropic/claude-sonnet-5 consult "..."`.
- **`deepseek`, `zai`, `mistral`, `groq`, `cerebras` vendors** — the same
  CLI-free direct-API path as `openrouter`, for OpenAI-compatible providers:
  DeepSeek, Z.ai GLM, Mistral, Groq, and Cerebras. Each needs only `curl` and
  its `<VENDOR>_API_KEY`; advise/consult only. A one-line `lib/common.sh`
  registry entry defines each endpoint, key env, and default model. See
  [`docs/model-capabilities-2026-09.md`](model-capabilities-2026-09.md).
- **`opencode` vendor** — headless dispatch through the OpenCode
  multi-provider aggregator CLI (`opencode run`). Advise mode pins OpenCode's
  built-in read-only `plan` agent; work mode uses `--auto`. Joins the default
  `coding-overflow` chain as its last fallback.

## What's new in v0.8.1

- **Claude Code plugin auto-loads the routing reminder** — the plugin now
  ships a `SessionStart` hook (`hooks/hooks.json`) that injects the routing
  reminder at session open (`startup|resume|clear`), so plugin installs get
  the persistent reminder with no edit to `~/.claude/CLAUDE.md`. The
  `install.sh` instruction-file reminder still covers the other CLIs.

## What's new in v0.8.0

- **Two new dispatch vendors** — `kimi` (Moonshot Kimi Code CLI) and `qwen`
  (Alibaba Qwen Code CLI) join the vendor set with the uniform runner
  contract: advise stays read-only, work auto-approves, API-key env is
  stripped so the CLIs use their own subscription logins, and empty output
  is a loud failure. Pin them with `--vendor kimi|qwen`.
- **coding-overflow grows a chain** — the quota relief valve now falls back
  grok → kimi → qwen before `off`, so it works with any one of the three
  vendors installed. Runners are contract-tested against fake binaries;
  real-model reports welcome.

## What's new in v0.7.1

- **Routing refresh (2026-07 model data)** — hardest-coding now dispatches
  GPT-5.6 Sol at **max** effort: Artificial Analysis Coding Agent Index v1.1
  scores Sol (max) at 80, the current state of the art, retiring the older
  xhigh-beats-max snapshot.
- **Claude backups sharpened** — the Claude Opus 4.8 fallback on
  hardest-coding and hard-judgment moves to **xhigh** effort, following
  Anthropic's guidance to use extra effort for difficult tasks and
  long-running work.

## What's new in v0.7.0

- **Preview any dispatch first** — `--dry-run` prints the fully resolved plan
  (vendor, model, mode, timeouts, side-effect decision) with no provider call
  and no job state.
- **Automate with versioned JSON** — one `--json` envelope for `--list`,
  `--explain`, `--validate`, and `jobs list|status|result|stats`, plus
  read-only `jobs wait`, `jobs audit`, and an offline `omnilane release-audit`
  gate with a deterministic manifest.
- **Drive local jobs end to end** — `jobs tail` peeks at live output,
  `jobs retry` re-dispatches a completed job fail-closed,
  `prune --older-than` ages out old jobs, and `--help` covers every command.
- **Install and complete safely** — `install.sh --check`/`--dry-run` report
  drift without writing, `omnilane completion bash|zsh` ships safe tab
  completion, and five macOS stock Bash 3.2 crashes are fixed.

## What's new in v0.6.0

- **Explain and validate routes offline** — inspect every fallback candidate
  with `--explain`, or lint the complete effective table with `--validate`,
  without invoking a provider or creating job state.
- **Inspect local health and outcomes** — bounded `jobs.sh stats` aggregates and
  `omnilane doctor --json` make local automation observable without exposing
  task or result bodies.
- **Compare runs in Live Board** — pin one loaded job as a memory-only reference
  and compare its model path and public result with the current selection.
- **Keep lock recovery quiet** — transient owner-file read races no longer leak
  misleading missing-file diagnostics.

## What's new in v0.5.1

- **Use Codex work outside Git** — ordinary directories remain supported;
  Omnilane never requires or runs `git init`.
- **Stop non-Git hangs cleanly** — the resolved per-call watchdog becomes an
  automatic process-group fuse when no whole-job timeout was configured, while
  explicit timeout precedence and exit semantics remain intact.
- **Trust the displayed version** — `VERSION` now drives `omnilane --version`
  and both plugin manifests, with CI checking the changelog and all five READMEs.
