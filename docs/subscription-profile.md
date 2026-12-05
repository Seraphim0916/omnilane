# Subscription profile: routing for the plans you actually have

The shipped `routing.yaml` puts the best model at the head of every lane, assuming the top personal tier of every vendor. `config/subscription-tiers.json` names that tier under `default_assumes`: Claude Ultra, ChatGPT Pro 500, Google AI Ultra and Grok Ultra.

Most people do not subscribe to every vendor at the top tier. `omnilane subscription` writes local lines in `~/.omnilane/routing.local.yaml` for the plans you actually have. Lanes it does not touch keep the shipped line.

## Commands

```bash
omnilane subscription detect [--json]          # read-only; no model requests
omnilane subscription set claude=ultra codex=plus gemini=pro grok=premium
omnilane subscription show [--json]
omnilane subscription plan [--json]            # prints the lines and the reason for each; writes nothing
omnilane subscription plan --apply             # backs up, writes, dry-runs; restores on failure
```

### What `detect` reads

| Vendor | Source | Confidence |
|---|---|---|
| claude | `~/.claude.json` → `oauthAccount.organizationType` and `organizationRateLimitTier` (only these two keys) | high |
| codex | `~/.codex/auth.json` → the payload of `tokens.id_token`, claim `https://api.openai.com/auth`.`chatgpt_plan_type`. The token is never printed. The claim can be stale, and a `pro` claim does not say which of the three Pro tiers you have. | medium |
| gemini | `agy models` (model ids) and `agy usage` (remaining percent). No plan name is exposed. | low (capability only) |
| grok | `grok models`. The CLI does not show the plan. | low (capability only) |

- Anything missing or unreadable is reported as `unknown`; nothing is guessed.
- `set` stores your declarations in `$OMNILANE_HOME/subscription.json` (directory 0700, file 0600). A declaration wins over detection.
- `set VENDOR=auto` removes a declaration. `set VENDOR=none` marks a vendor you do not have.

## How `plan` decides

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
   - Models with their own cap count as small pools, for example Fable on Max and Ultra.
4. **Tail rows.** The remaining callable shipped rows follow the chosen head, so `--vendor` and low caller ceilings still resolve. Rows your tiers cannot call are dropped. For example, Gemini 4 Argon and Gemini 3.8 Flash are Enterprise-only in Antigravity.

`--apply` makes the change as a single step that either completes or leaves nothing changed:
- It copies the existing local file to `routing.local.yaml.bak-<time>` and writes the new one.
- It runs `dispatch.sh --explain` for every overridden lane.
- If any lane fails to resolve, it restores the previous file.
- Nothing is ever applied automatically.

## Out of scope

- Reordering on live remaining quota.
- Failing over after a quota error.

Both are dispatch-time concerns. This profile is a static ordering.

## Tier data

`config/subscription-tiers.json`:
- Every price, model list and pool class cites the vendor's own page, with a short quote and a retrieval date.
- Values a page does not state are `null` and listed under `gaps`; they are never estimated.
