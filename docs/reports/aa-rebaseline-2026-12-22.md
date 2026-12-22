# Claude Opus 5.6 and Sonnet 5.6 — AA Intelligence Index v5.1

`aa-v5.1-2026-12-22-v1` is **proposed**, pending Vincent's review. The registry pin identifies these bytes; it does not record approval or host verification.

The [merged extract](aa-v5.1-extract-2026-12-22.json) keeps all 65 [December 21 records](aa-v5.1-extract-2026-12-21.json) unchanged. It adds five records each from the [Opus](aa-v5.1-opus-5-6-extract-2026-12-22.json) and [Sonnet](aa-v5.1-sonnet-5-6-extract-2026-12-22.json) pages, selected by the respective family slug. No other comparison records or missing fields were imported.

| Claude Code ID | max | xhigh | high | medium | low |
|---|---:|---:|---:|---:|---:|
| `claude-opus-5-6` | 65 | 62 | 61 | 59 | 59 |
| `claude-sonnet-5-6` | 59 | 57 | 54 | 49 | 46 |

The [Claude evidence](aa-claude-evidence-2026-12-22.md) shows the two-decimal index alongside the integer score, rounded half-up from full precision. The unsuffixed max names are “Claude Opus 5.6” and “Claude Sonnet 5.6” (`fallback: null`). The other eight names specify “Default Fallback” (`fallback: "default"`). No prior score changed. AA has no Mythos 5.2 page; its five scores remain estimates copied from Fable 5.2 at matching effort.

Use the exact IDs. The captures do not show where Claude Code's floating aliases point. Tier eligibility follows each 5.5 family; the ten selector/effort pairs still need host probes before model-initiated dispatch.

## Optional lane change

`python3 scripts/aa_rebaseline.py value --extract docs/reports/aa-v5.1-extract-2026-12-22.json` changes only `fast-agentic` among the seven value lanes. Opus 5.6 Low (ceilings 59–65) and Sonnet 5.6 Low (46–58) meet the 10-second cap at 6.81 and 6.77 seconds to first answer, scoring 0.794 and 0.736 on AutomationBench. The proposal puts those two picks first, then retains the previous order starting at Sol Medium. This is not a measured win over Sol: its comparable timing is missing.

The rule still picks Helium Medium (40–45) and Low (38–39) below them. As in the [December 21 review](aa-rebaseline-2026-12-19.md#helium-measurements-on-2026-12-21), the static chain does not adopt that separate Gemini reorder. Purpose-specific lanes such as `consult` are unchanged. See the [lane measurements](../model-capabilities-2026-09.md#current-lane-measurements).

## Reproduction

Rebuild from the policy at `2d02a79` saved as `$BASE`:

```sh
python3 scripts/aa_rebaseline.py build --base "$BASE" --extract docs/reports/aa-v5.1-extract-2026-12-22.json --as-of 2026-12-22
python3 scripts/aa_rebaseline.py report --old "$BASE"
python3 scripts/aa_rebaseline.py compat-entry
```

Registry SHA-256: `ffd468152d3335db9dd706823d6e5e88137d0289bbe8b1d3b5cb6e2df9dbb768`.
