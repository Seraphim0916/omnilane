# Claude Opus 5.6 and Sonnet 5.6 — AA Intelligence Index v5.1

On 2026-12-22 the operator approved both the **lane order** and the score registry `aa-v5.1-2026-12-22-v1`. Approval does not change scores or prove a host's transport.

The [merged extract](aa-v5.1-extract-2026-12-22.json) keeps all 65 [December 21 records](aa-v5.1-extract-2026-12-21.json) unchanged. It adds five records each from the [Opus](aa-v5.1-opus-5-6-extract-2026-12-22.json) and [Sonnet](aa-v5.1-sonnet-5-6-extract-2026-12-22.json) pages, selected by the respective family slug. No other comparison records or missing fields were imported.

| Claude Code ID | max | xhigh | high | medium | low |
|---|---:|---:|---:|---:|---:|
| `claude-opus-5-6` | 65 | 62 | 61 | 59 | 59 |
| `claude-sonnet-5-6` | 59 | 57 | 54 | 49 | 46 |

The [Claude evidence](aa-claude-evidence-2026-12-22.md) shows the two-decimal index alongside the integer score, rounded half-up from full precision. The unsuffixed max names are “Claude Opus 5.6” and “Claude Sonnet 5.6” (`fallback: null`). The other eight names specify “Default Fallback” (`fallback: "default"`). No prior score changed. AA has no Mythos 5.2 page; its five scores remain estimates copied from Fable 5.2 at matching effort.

Use the exact IDs. The captures do not show where Claude Code's floating aliases point. Tier eligibility follows each 5.5 family; the ten selector/effort pairs still need host probes before model-initiated dispatch.

## Approved lane order — 2026-12-22

The [lane extract](aa-v5.1-lane-measures-2026-12-22.json) is separate from the score extract above. It contains 56 distinct AA records for 62 eligible routing configurations. Some Claude and Gemini selectors share the same AA slug. Each source lists its page URL, capture time, page hash and selected slugs. Each record comes intact from its family page.

- `hardest-coding` now uses Terminal-Bench 4.1 and FrontierCode-AA 2.0. Opus 5.6 high (0.677 / 0.532) leads, then Opus 5.6 medium and Carbon High.
- `bulk-mechanical` uses Terminal-Bench 4.1 with the same two-minute allowance per task. GPT-6.2 Sol high leads, then Sol medium and GPT-6.3 Astra low.
- `hard-judgment` puts Opus 5.6 xhigh first **by cost**. It scores one percentage point less than Fable 5.2 xhigh on HLE Diamond (74.8% vs 75.8%). Both the gap and the Briefcase overall Elo difference (1702 vs 1731) fit the existing 0.02 and 150 bands. AA's index run costs about $2,410 vs $12,391. Fable xhigh and high follow.
- `fast-agentic` no longer needs a timing exception. Opus 5.6 low, Sol medium and Sonnet 5.6 low take 252, 245 and 156 seconds per task, respectively. All three meet the separate ten-second first-answer cap. Their AutomationBench scores are 0.794, 0.647 and 0.736. The four value picks are Opus low, Sonnet low, Helium Medium and Helium Low; Sol medium starts the fallback list.
- `consult` adds Opus 5.6 xhigh (index 61.99, highest below max) ahead of the existing chain. No other candidate moves relative to its peers.

`taste-final` uses Briefcase overall Elo alone and keeps its order. `ui-draft` and `long-context` keep their order because AA has published no MMMU-Pro or mlcrOverall data for either 5.6 model below max. `triage`, `live-search`, `coding-overflow` and the disabled `arbitrate` are unchanged.

All seven value lanes list distinct picks from the highest ceiling down, then surviving scored fallbacks in their previous order. No max effort is included. A static order cannot realize every ceiling's optimum: at 61, for example, `hardest-coding` reaches Opus high before the rule's preferred medium. The `value` command lists these exceptions.

## Reproduce the [lane tables](../model-capabilities-2026-09.md#current-lane-measurements) offline

```sh
LANES=docs/reports/aa-v5.1-lane-measures-2026-12-22.json
python3 scripts/aa_rebaseline.py value --extract "$LANES"
python3 scripts/aa_rebaseline.py lanes --extract "$LANES"
```

For a subscription-specific comparison, pass `--extract "$LANES"` to `omnilane subscription plan`; its default score extract does not include all of these measures.

## Reproduce the score registry

Rebuild from the policy at `2d02a79` saved as `$BASE`:

```sh
python3 scripts/aa_rebaseline.py build --base "$BASE" --extract docs/reports/aa-v5.1-extract-2026-12-22.json --as-of 2026-12-22 \
  --approval approved --approval-basis 'Operator approval of the AA v5.1 score registry on 2026-12-22. Host transport proof remains separate.'
python3 scripts/aa_rebaseline.py report --old "$BASE"
python3 scripts/aa_rebaseline.py compat-entry
```

Registry SHA-256: `a32f69b073c4c48696ce0b83025c77ea8c1ce74eafb1085544d514b840da7c0d`.
