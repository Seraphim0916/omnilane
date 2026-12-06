# Subscription profile: routing for the plans you actually have

The shipped `routing.yaml` puts the best model at the head of every lane, assuming the top personal tier of every vendor. `config/subscription-tiers.json` names that tier under `default_assumes`: Claude Ultra, ChatGPT Pro 500, Google AI Ultra and Grok Ultra.

Most people do not subscribe to every vendor at the top tier. `omnilane subscription` writes local lines in `~/.omnilane/routing.local.yaml` for the plans you actually have. Lanes it does not touch keep the shipped line.

## Commands

```bash
omnilane subscription detect [--json]          # read-only; no model requests
omnilane subscription set claude=ultra codex=plus gemini=pro
omnilane subscription show [--json]
omnilane subscription plan [--json]            # prints the lines and the reason for each; writes nothing
omnilane subscription plan --apply             # validates, backs up, writes, dry-runs; restores on failure
```

### What `detect` reads

| Vendor | Source | Confidence |
|---|---|---|
| claude | `~/.claude.json` (or `$CLAUDE_CONFIG_DIR/.claude.json` when that variable is set and the file exists) → `oauthAccount.organizationType` and `organizationRateLimitTier` (only these two keys) | high |
| codex | `~/.codex/auth.json` (or `$CODEX_HOME/auth.json`) → the payload of `tokens.id_token`, claim `https://api.openai.com/auth`.`chatgpt_plan_type`. The token is never printed. The claim values are mapped with the names the Codex CLI itself shows (`openai/codex` `codex-rs/tui/src/status/helpers.rs`): `plus` → Plus, `prolite` → Pro 100, `pro` → Pro 200, `promax` → Pro 500. Any other value is `unknown`. The claim can be stale until Codex refreshes its login. | medium |
| gemini | `agy models` (model ids). No plan name is exposed. | low (capability only) |
| grok | `grok models`. The CLI does not show the plan. | low (capability only) |

- Anything missing, unreadable or of an unexpected shape is reported as `unknown`, with a note naming the source; `detect` still exits 0. Nothing is guessed.
- Detection reads the account the default files hold. With two accounts, or after a plan change, re-run `detect` (it is free: no model request) or declare the tier.
- `set` stores your declarations in `$OMNILANE_HOME/subscription.json` (directory 0700, file 0600). A declaration wins over detection.
- A tier name is `[a-z0-9_]+`. `set` rejects anything else with exit 2, and a hand-edited `subscription.json` entry that breaks this rule is ignored with a warning. When a declaration differs from what `detect` reads, `plan` prints a `note:` line saying which tier wins (`--json`: `declared_overrides_detected`).
- `set VENDOR=auto` removes a declaration. `set VENDOR=none` marks a vendor you do not have.

## How `plan` decides

**Unknown plans.** A vendor whose plan is unknown (not detected, not declared) is planned as the shipped top tier in `default_assumes`. Its rows keep every place the shipped table gives them, and they may head a lane that is rebuilt because a *known* plan is too small. With no known plan at all, every lane keeps the shipped line and nothing is written.

For each lane in `routing.yaml`:

1. **Keep the shipped line if its head fits your plans.** The head must be callable on your tier and pass the pool rules below.
2. **Otherwise rebuild the line.**
   - Value lanes (`VALUE_LANES` in `scripts/aa_rebaseline.py`) re-run the repo's own value rule, `aa_rebaseline.value_picks`, on only the rows your tiers can call.
   - Purpose-ordered lanes (triage, consult, live-search, coding-overflow) keep the shipped order, restricted to callable rows.
3. **Pool rules.**
   - Each tier has a pool class: `large`, `medium` or `small`.
   - A row from a `small` or unknown pool may not head a high-volume lane: hardest-coding, bulk-mechanical, triage or fast-agentic.
   - The head of a purpose-bound lane (consult, coding-overflow) must come from a vendor other than your largest pool. When every vendor ties for the largest pool, this rule does not apply.
   - Rows that may not head a lane stay in the chain behind those that may.
   - Models with their own cap count as small pools, for example Fable on Max and Ultra. So a capped model never heads a high-volume lane, but it may keep a low-volume head such as hard-judgment; `plan` then says "capped model (counted as a small pool)" in the reason. The cap limits volume, and a low-volume lane sends few requests.
4. **Tail rows.** The remaining callable shipped rows follow the chosen head, so `--vendor` and low caller ceilings still resolve. Rows your tiers cannot call are dropped. For example, Gemini 4 Argon and Gemini 3.8 Flash are Enterprise-only in Antigravity.

A lane is only overridden when a better head exists; a rebuilt line that equals the shipped line, or one where no row may head, keeps the shipped line.

When the shipped head cannot be called on your tiers (for example its vendor is `none`) and no other row may head the lane, `plan` prints `keep (head not callable; no row may replace it)`. The dispatcher skips the unavailable rows of that line at run time.

### `--apply` and your own `routing.local.yaml`

The generated file starts with a marker line that carries the SHA-256 of the rest of the file. `--apply` replaces an existing `routing.local.yaml` only when that marker is present and the hash still matches, that is, when the file was generated and nobody edited it since.
- A file without the marker, or with edited lines, is treated as hand-written: `--apply` prints the lane lines to merge by hand and exits 3. It never replaces your file. When the plan has no lane to change, it says so, leaves your file as it is and exits 0.
- To take ownership of a generated file, delete its first line; from then on it is yours and `--apply` leaves it alone.
- When `routing.local.yaml` is a symbolic link, `--apply` refuses (exit 3) rather than replace the link with a regular file.

When it may write, `--apply` either completes or leaves nothing changed:
- It writes the new table to a temporary file and runs `dispatch.sh --validate` on it. A table with any `FAIL` is never written.
- It copies a previous generated file to `routing.local.yaml.bak-<time>`, then moves the new file into place.
- It runs `dispatch.sh --explain` for every overridden lane; if one fails to resolve, the previous file is restored.
- The output is reproducible: the same tiers give the same bytes. Re-running with nothing changed writes nothing.
- Nothing is ever applied automatically.

## Out of scope

- Reordering on live remaining quota.
- Failing over after a quota error.
- Merging the plan into a hand-written `routing.local.yaml` (it prints the lines instead).
- Several accounts per vendor (the default config files decide).

Both are dispatch-time concerns. This profile is a static ordering.

## Tier data

`config/subscription-tiers.json`:
- Every price, model list and pool class cites the vendor's own page, with a short quote and a retrieval date.
- Values a page does not state are `null` and listed under `gaps`; they are never estimated.
