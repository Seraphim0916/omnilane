# AA Intelligence Index v5.1 refresh · 2026-12-19

Source: codex-s / MacStudio. Candidate snapshot `aa-v5.1-2026-12-19-v1`. Staging scope only, 2026-12-19 operator directive to update AA and reorder routing. Live adoption requires separate review.

## Model Freshness Check (2026-12-19)

The [Google announcement](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) and [Antigravity model list](https://antigravity.google/docs/models) identify Helium as the Hydrogen successor. The new [AA model page](https://artificialanalysis.ai/models/gemini-helium) was available during capture (HTTP 200, `gemini-4-helium` 404). Its XHigh measurement of 54.76 rounds to Google's 55. Use AA measurements directly. Hosted models require plan access and a separate successful local probe. No weights or local inference are needed on this M4 Max / 64 GB host.

| AA model | Release | Top index | Role |
|---|---|---:|---|
| [gemini-4-hydrogen](https://artificialanalysis.ai/models/gemini-4-hydrogen) | 2026-11-12 | 49.93 | prior fallback |
| [gemini-helium](https://artificialanalysis.ai/models/gemini-helium) | 2026-12-18 | 54.76 | new gated selector |
| [gemini-4-carbon](https://artificialanalysis.ai/models/gemini-4-carbon) | 2026-10-28 | 55.12 | coding and UI value picks |
| [gemini-4-neon](https://artificialanalysis.ai/models/gemini-4-neon) | 2026-11-18 | 59.10 | consult and search fallback |

## Capture and transport

- [112 AA pages, 65 scored model tiers](aa-v5.1-extract-2026-12-19.json), SHA-256 `8065d25a74364ec75145591d678f05295acd251400177dc17140537d57472158`. Resolved 26 field conflicts by the recorded merge rule. No index conflicts. No earlier scores filled into this extract. The extra spelling `claude-haiku-4-5` returned 404. Both canonical `claude-4-5-haiku` pages were captured.
- AA removed scores for Argon and several legacy families. Previous measures and older comparison scores do not authorize dispatch. See the full difference below. The Orchestrator bound uses max(Neon High, Carbon High) = 57 for target checks only, never caller authority.
- MacStudio agy 1.6.0 returned OK with exit 0 for XHigh, High, Medium and Low through the standard Headroom endpoint at 02:38–02:39 CST. The earlier 403 preceded the upstream endpoint correction. It did not establish model unavailability. All four tiers require exact host proof before routing. Minimal is comparison-only. In consult and live-search XHigh falls back to Helium High and then Hydrogen High. The other tiers retain their matching Hydrogen fallback.
- 64 AA-measured configurations (including six Claude tiers also exposed by agy), five matching-effort Mythos equivalents, one target-only proxy, seven comparisons, 74 aliases. The exact model and effort determine eligibility.

## Helium measurements on 2026-12-21

The [AA page](https://artificialanalysis.ai/models/gemini-helium) captured at 13:26 CST (SHA-256 `1164eae616a8d285bdf723cf32e267de8cc490e4bccbdcab4b3b9117d09b310b`) embedded 218 records. The [measurement companion](aa-v5.1-extract-2026-12-21.json) replaces the five Helium tiers with the normalized projection from this capture. It retains the other 60 records and all index scores from the approved base. The registry and its compatibility archive are unchanged.

| Effort | First answer (s) | Output tok/s | AutomationBench-AA v1.5 | Terminal-Bench 4.1 | FrontierCode-AA 2.0 | Omniscience hallucination |
|---|---:|---:|---:|---:|---:|---:|
| XHigh | 26.19 | 244 | 85.2% | 61.6% | 40.2% | 18.1% |
| High | 14.11 | 250 | 80.5% | 58.1% | 37.1% | 15.8% |
| Medium | 6.36 | 244 | 69.8% | 39.4% | 23.8% | 19.9% |

The 10 s fast-agentic cap excludes XHigh and High. Running `value` against the companion changes the empty fast-agentic list to Helium Medium (ceilings 40–62, 0.6983, 6.357 s, $660.52 index run) then Low (38–39, 0.6069, 2.999 s, $168.61). The other six computed chains match exactly. Many other tiers still lack comparable timings. Keep the configured Sol Medium lead and transport checks pending broader measurements and controller review. Live-search has no value rule. The newly visible rates do not change its configured order. Terminal-Bench 4.1, HLE Diamond, CritPt Agentic Hard and GDP PDF All Pass never supply older benchmark columns.

The decisions and computed picks below describe the original 2026-12-19 snapshot.

## Lane decisions

Six value lanes take the complete distinct picks in order, then keep still-scored fallbacks. A static chain cannot reproduce every non-monotone optimum. See the exact ceiling exceptions below. Triage moves to Terra Low (25, $63, 108 s/task) over Luna High (19, $68, 313 s/task). Consult keeps specialist blocks with Astra XHigh first. Fast-agentic retains Sol Medium because AA supplied no per-effort time-to-first-token, with Astra Low (73 s/task) ahead of Sol Low (138 s/task). Grok retains real-time search and quota relief. Neon High leads Gemini search by knowledge score, Carbon High leads overflow by Terminal-Bench 4.0. At equal rounded index 55, Carbon High (55.12) precedes Helium XHigh (54.76) in consult on raw quality. For search the knowledge scores are Neon High 53.77, Carbon High 53.50, Helium XHigh 47.97 and Helium High 46.53. Helium XHigh was not a value pick on any of the six computed lanes. No published Terminal-Bench 4.0, long-context mlcrOverall or AutomationBench score was imputed. Arbitrate stays off.

| Lane | Old first | New first | Old Gemini | New Gemini |
|---|---|---|---|---|
| hardest-coding | codex gpt-6.2-astra xhigh | gemini gemini-4-carbon-high - | carbon-high → carbon-low → argon-high → hydrogen-high → neon-high → argon-medium → 3.8-flash-medium | carbon-high → carbon-low → helium-high → hydrogen-high → neon-high |
| bulk-mechanical | codex gpt-6.2-sol medium | codex gpt-6.2-sol medium | argon-high → hydrogen-high → neon-high → 3.8-flash-medium | helium-high → hydrogen-high → neon-high |
| triage | codex gpt-6-luna high | codex gpt-6.1-terra low | argon-high → hydrogen-high → neon-high → 3.8-flash-low | helium-low → hydrogen-low → neon-low |
| hard-judgment | claude claude-fable-5-2 xhigh | claude claude-fable-5-2 xhigh | argon-high → hydrogen-high → neon-high → 3.8-flash-high → 3.8-flash-medium | helium-high → hydrogen-high → neon-high |
| taste-final | claude claude-sonnet-5-5 xhigh | claude claude-sonnet-5-5 xhigh | argon-high → hydrogen-high → neon-high → 3.8-flash-medium | helium-high → hydrogen-high → neon-high |
| consult | codex gpt-6.3-astra xhigh | codex gpt-6.3-astra xhigh | argon-high → hydrogen-high → neon-high → 3.8-flash-high | neon-high → carbon-high → helium-xhigh → helium-high → hydrogen-high |
| ui-draft | gemini gemini-4-carbon-medium - | gemini gemini-4-carbon-medium - | carbon-medium → argon-medium → argon-high → hydrogen-high → neon-high → 3.8-flash-high → 3.8-flash-medium | carbon-medium → helium-high → hydrogen-high → neon-high |
| long-context | codex gpt-6.2-astra xhigh | codex gpt-6.2-sol high | argon-high → hydrogen-high → neon-high → 3.8-flash-medium | helium-high → hydrogen-high → neon-high |
| fast-agentic | codex gpt-6.2-sol medium | codex gpt-6.2-sol medium | argon-high → hydrogen-high → neon-high → 3.8-flash-medium | helium-medium → hydrogen-medium → helium-high → hydrogen-high → neon-high |
| live-search | grok grok-4.7 high | grok grok-4.7 high | argon-high → hydrogen-high → neon-high → 3.8-flash-high | neon-high → carbon-high → helium-xhigh → helium-high → hydrogen-high |
| coding-overflow | grok grok-4.7 high | grok grok-4.7 high | argon-high → hydrogen-high → neon-high → 3.8-flash-high | carbon-high → neon-high → helium-high → hydrogen-high |
| arbitrate | off - - | off - - | — | — |

## Computed picks

**hardest-coding** — Terminal-Bench 4.0, band 0.02; SciCode within 0.05; near-ties only

- gemini gemini-4-carbon high (score 55)
- gemini gemini-4-carbon low (score 50)
- claude claude-opus-5-5 high (score 48)
- claude claude-sonnet-5-5 xhigh (score 46)
- claude claude-opus-5-5 medium (score 45)
- codex gpt-6.1-terra xhigh (score 41)
- claude claude-sonnet-5-5 high (score 38)

**bulk-mechanical** — Terminal-Bench 4.0, band 0.06; minutes / task within 2.0; wide band

- codex gpt-6.2-sol medium (score 48)
- codex gpt-6.1-terra xhigh (score 41)
- codex gpt-6.1-terra high (score 38)
- codex gpt-6.2-sol low (score 36)
- codex gpt-6.1-terra medium (score 34)
- ceiling 45: the chain gives codex/gpt-6-1-terra-xhigh, the rule prefers codex/gpt-6-1-terra-high
- ceiling 44: the chain gives codex/gpt-6-1-terra-xhigh, the rule prefers codex/gpt-6-2-sol-low
- ceiling 43: the chain gives codex/gpt-6-1-terra-xhigh, the rule prefers codex/gpt-6-2-sol-low
- ceiling 42: the chain gives codex/gpt-6-1-terra-xhigh, the rule prefers codex/gpt-6-2-sol-low
- ceiling 41: the chain gives codex/gpt-6-1-terra-xhigh, the rule prefers codex/gpt-6-2-sol-low
- ceiling 40: the chain gives codex/gpt-6-1-terra-high, the rule prefers codex/gpt-6-1-terra-medium
- ceiling 39: the chain gives codex/gpt-6-1-terra-high, the rule prefers codex/gpt-6-1-terra-medium
- ceiling 38: the chain gives codex/gpt-6-1-terra-high, the rule prefers codex/gpt-6-1-terra-medium

**hard-judgment** — HLE, band 0.02; Briefcase analytical Elo within 150; near-ties only

- claude claude-fable-5-2 xhigh (score 59)
- claude claude-fable-5-2 high (score 58)
- claude claude-fable-5-2 medium (score 54)
- claude claude-fable-5-2 low (score 51)
- claude claude-opus-5-5 medium (score 45)
- claude claude-opus-5-5 low (score 32)

**taste-final** — Briefcase overall Elo, band 30; Briefcase presentation Elo within 100; near-ties only

- claude claude-sonnet-5-5 xhigh (score 46)
- claude claude-sonnet-5-5 high (score 38)

**ui-draft** — MMMU-Pro, band 0.01; Terminal-Bench 4.0 within 0.05; wide band

- gemini gemini-4-carbon medium (score 53)
- claude claude-opus-5-5 medium (score 45)
- codex gpt-6.3-astra low (score 39)

**fast-agentic** — AutomationBench, band 0.03; minutes / task within 1.0; wide band


**long-context** — mlcrOverall, band 0.02; near-ties only

- codex gpt-6.2-sol high (score 51)
- codex gpt-6.2-sol low (score 36)
- codex gpt-6-luna xhigh (score 21)
- ceiling 51: the chain gives codex/gpt-6-2-sol-high, the rule prefers codex/gpt-6-2-sol-low

## Scores

The prior column includes historical comparison rows at their recorded versions. Empty current values mean no reusable v5.1 score.

| Config | Prior raw → integer | v5.1 raw → integer | Current role |
|---|---:|---:|---|
| claude/claude-4-5-haiku-reasoning | 7.43 → 7 | — | withdrawn / no current score |
| claude/claude-fable-5-1 | 49.28 → 49 | — | withdrawn / no current score |
| claude/claude-fable-5-1-high | 47.17 → 47 | — | withdrawn / no current score |
| claude/claude-fable-5-1-low | 38.68 → 39 | — | withdrawn / no current score |
| claude/claude-fable-5-1-medium | 43.22 → 43 | — | withdrawn / no current score |
| claude/claude-fable-5-1-xhigh | 50.04 → 50 | — | withdrawn / no current score |
| claude/claude-fable-5-2 | 64.77 → 65 | 61.62 → 62 | AA |
| claude/claude-fable-5-2-high | 61.87 → 62 | 58.05 → 58 | AA |
| claude/claude-fable-5-2-low | 53.89 → 54 | 50.64 → 51 | AA |
| claude/claude-fable-5-2-medium | 56.32 → 56 | 53.54 → 54 | AA |
| claude/claude-fable-5-2-xhigh | 62.22 → 62 | 58.99 → 59 | AA |
| claude/claude-haiku-5-5 | 36.54 → 37 | 34.05 → 34 | AA |
| claude/claude-haiku-5-5-high | 29.98 → 30 | 26.26 → 26 | AA |
| claude/claude-haiku-5-5-low | 18.62 → 19 | 17.17 → 17 | AA |
| claude/claude-haiku-5-5-medium | 24.6 → 25 | 22.1 → 22 | AA |
| claude/claude-haiku-5-5-xhigh | 34.59 → 35 | 31.21 → 31 | AA |
| claude/claude-mythos-5-2 | 64.77 → 65 | 61.62 → 62 | vendor-equivalent |
| claude/claude-mythos-5-2-high | 61.87 → 62 | 58.05 → 58 | vendor-equivalent |
| claude/claude-mythos-5-2-low | 53.89 → 54 | 50.64 → 51 | vendor-equivalent |
| claude/claude-mythos-5-2-medium | 56.32 → 56 | 53.54 → 54 | vendor-equivalent |
| claude/claude-mythos-5-2-xhigh | 62.22 → 62 | 58.99 → 59 | vendor-equivalent |
| claude/claude-opus-5 | 44.16 → 44 | — | withdrawn / no current score |
| claude/claude-opus-5-5 | 59.12 → 59 | 55.13 → 55 | AA |
| claude/claude-opus-5-5-high | 51.79 → 52 | 47.64 → 48 | AA |
| claude/claude-opus-5-5-low | 34.75 → 35 | 31.77 → 32 | AA |
| claude/claude-opus-5-5-medium | 48.26 → 48 | 44.71 → 45 | AA |
| claude/claude-opus-5-5-xhigh | 57.52 → 58 | 53.57 → 54 | AA |
| claude/claude-opus-5/high/adaptive | 44.16 → 44 | — | withdrawn / no current score |
| claude/claude-opus-5/low/adaptive | 44.16 → 44 | — | withdrawn / no current score |
| claude/claude-opus-5/medium/adaptive | 44.16 → 44 | — | withdrawn / no current score |
| claude/claude-opus-5/xhigh/adaptive | 44.16 → 44 | — | withdrawn / no current score |
| claude/claude-sonnet-5-5 | 54.73 → 55 | 51.96 → 52 | AA |
| claude/claude-sonnet-5-5-high | 41.48 → 41 | 37.67 → 38 | AA |
| claude/claude-sonnet-5-5-low | 25.6 → 26 | 23.09 → 23 | AA |
| claude/claude-sonnet-5-5-medium | 30.87 → 31 | 27.87 → 28 | AA |
| claude/claude-sonnet-5-5-xhigh | 49.87 → 50 | 46.4 → 46 | AA |
| codex/gpt-5-6-luna | 23.79 → 24 | — | withdrawn / no current score |
| codex/gpt-5-6-terra | 32.24 → 32 | — | withdrawn / no current score |
| codex/gpt-5.6-luna/high/reasoning | 23.79 → 24 | — | withdrawn / no current score |
| codex/gpt-5.6-luna/low/reasoning | 23.79 → 24 | — | withdrawn / no current score |
| codex/gpt-5.6-luna/medium/reasoning | 23.79 → 24 | — | withdrawn / no current score |
| codex/gpt-5.6-luna/xhigh/reasoning | 23.79 → 24 | — | withdrawn / no current score |
| codex/gpt-5.6-terra/high/reasoning | 32.24 → 32 | — | withdrawn / no current score |
| codex/gpt-5.6-terra/low/reasoning | 32.24 → 32 | — | withdrawn / no current score |
| codex/gpt-5.6-terra/medium/reasoning | 32.24 → 32 | — | withdrawn / no current score |
| codex/gpt-5.6-terra/xhigh/reasoning | 32.24 → 32 | — | withdrawn / no current score |
| codex/gpt-6-1-sol | 54.66 → 55 | — | withdrawn / no current score |
| codex/gpt-6-1-sol-high | 50.28 → 50 | — | withdrawn / no current score |
| codex/gpt-6-1-sol-low | 34.8 → 35 | — | withdrawn / no current score |
| codex/gpt-6-1-sol-medium | 46.35 → 46 | — | withdrawn / no current score |
| codex/gpt-6-1-sol-xhigh | 52.41 → 52 | — | withdrawn / no current score |
| codex/gpt-6-1-terra | 51.39 → 51 | 46.99 → 47 | AA |
| codex/gpt-6-1-terra-high | 42.54 → 43 | 37.93 → 38 | AA |
| codex/gpt-6-1-terra-low | 29.42 → 29 | 25.02 → 25 | AA |
| codex/gpt-6-1-terra-medium | 38.11 → 38 | 33.7 → 34 | AA |
| codex/gpt-6-1-terra-non-reasoning | 30.47 → 30 | 28.21 → 28 | AA |
| codex/gpt-6-1-terra-xhigh | 45.25 → 45 | 41.07 → 41 | AA |
| codex/gpt-6-2-astra | 62.19 → 62 | — | withdrawn / no current score |
| codex/gpt-6-2-astra-high | 60.29 → 60 | — | withdrawn / no current score |
| codex/gpt-6-2-astra-low | 45.65 → 46 | — | withdrawn / no current score |
| codex/gpt-6-2-astra-medium | 57.05 → 57 | — | withdrawn / no current score |
| codex/gpt-6-2-astra-xhigh | 61.76 → 62 | — | withdrawn / no current score |
| codex/gpt-6-2-sol | 57.26 → 57 | 53.81 → 54 | AA |
| codex/gpt-6-2-sol-high | 54.84 → 55 | 51.06 → 51 | AA |
| codex/gpt-6-2-sol-low | 40.55 → 41 | 35.91 → 36 | AA |
| codex/gpt-6-2-sol-medium | 52.43 → 52 | 47.89 → 48 | AA |
| codex/gpt-6-2-sol-xhigh | 55.63 → 56 | 51.79 → 52 | AA |
| codex/gpt-6-3-astra | 64.03 → 64 | 61.46 → 61 | AA |
| codex/gpt-6-3-astra-high | 61.05 → 61 | 57.64 → 58 | AA |
| codex/gpt-6-3-astra-low | 43.24 → 43 | 38.63 → 39 | AA |
| codex/gpt-6-3-astra-medium | 57.24 → 57 | 53.68 → 54 | AA |
| codex/gpt-6-3-astra-persistent | 62.96 → 63 | — | withdrawn / no current score |
| codex/gpt-6-3-astra-xhigh | 62.17 → 62 | 58.93 → 59 | AA |
| codex/gpt-6-astra | 56.85 → 57 | — | withdrawn / no current score |
| codex/gpt-6-astra-high | 54.9 → 55 | — | withdrawn / no current score |
| codex/gpt-6-astra-low | 43.49 → 43 | — | withdrawn / no current score |
| codex/gpt-6-astra-medium | 51.71 → 52 | — | withdrawn / no current score |
| codex/gpt-6-astra-xhigh | 55.36 → 55 | — | withdrawn / no current score |
| codex/gpt-6-luna | 27.86 → 28 | 24.39 → 24 | AA |
| codex/gpt-6-luna-high | 21.48 → 21 | 18.77 → 19 | AA |
| codex/gpt-6-luna-low | 9.67 → 10 | 8.92 → 9 | AA |
| codex/gpt-6-luna-medium | 18.45 → 18 | 16.28 → 16 | AA |
| codex/gpt-6-luna-non-reasoning | 9.44 → 9 | 9.0 → 9 | AA |
| codex/gpt-6-luna-xhigh | 23.45 → 23 | 20.57 → 21 | AA |
| codex/gpt-6-sol | 44.1 → 44 | — | withdrawn / no current score |
| codex/gpt-6-sol/high/reasoning | 44.1 → 44 | — | withdrawn / no current score |
| codex/gpt-6-sol/low/reasoning | 44.1 → 44 | — | withdrawn / no current score |
| codex/gpt-6-sol/medium/reasoning | 44.1 → 44 | — | withdrawn / no current score |
| codex/gpt-6-sol/xhigh/reasoning | 44.1 → 44 | — | withdrawn / no current score |
| codex/gpt-oss-120b | 3.82 → 4 | — | withdrawn / no current score |
| codex/gpt-oss-120b/low/reasoning | 3.82 → 4 | — | withdrawn / no current score |
| gemini/claude-opus-5-5-high | 51.79 → 52 | 47.64 → 48 | AA |
| gemini/claude-opus-5-5-low | 34.75 → 35 | 31.77 → 32 | AA |
| gemini/claude-opus-5-5-medium | 48.26 → 48 | 44.71 → 45 | AA |
| gemini/claude-sonnet-5-5-high | 41.48 → 41 | 37.67 → 38 | AA |
| gemini/claude-sonnet-5-5-low | 25.6 → 26 | 23.09 → 23 | AA |
| gemini/claude-sonnet-5-5-medium | 30.87 → 31 | 27.87 → 28 | AA |
| gemini/gemini-3-1-pro-preview | 29.72 → 30 | — | withdrawn / no current score |
| gemini/gemini-3-5-flash-lite | 11.66 → 12 | — | withdrawn / no current score |
| gemini/gemini-3-8-flash | 30.7 → 31 | — | withdrawn / no current score |
| gemini/gemini-3-8-flash-low | 22.5 → 22 | — | withdrawn / no current score |
| gemini/gemini-3-8-flash-medium | 30.08 → 30 | — | withdrawn / no current score |
| gemini/gemini-4-argon | 50.51 → 51 | — | withdrawn / no current score |
| gemini/gemini-4-argon-medium | 47.71 → 48 | — | withdrawn / no current score |
| gemini/gemini-4-argon/low/unspecified | 47.71 → 48 | — | withdrawn / no current score |
| gemini/gemini-4-carbon | 60.13 → 60 | 55.12 → 55 | AA |
| gemini/gemini-4-carbon-low | 54.17 → 54 | 50.22 → 50 | AA |
| gemini/gemini-4-carbon-medium | 58.36 → 58 | 53.39 → 53 | AA |
| gemini/gemini-4-hydrogen | 54.07 → 54 | 49.93 → 50 | comparison |
| gemini/gemini-4-hydrogen-high | 50.99 → 51 | 46.77 → 47 | AA |
| gemini/gemini-4-hydrogen-low | 26.89 → 27 | 22.03 → 22 | AA |
| gemini/gemini-4-hydrogen-medium | 41.13 → 41 | 35.98 → 36 | AA |
| gemini/gemini-4-neon | 61.55 → 62 | 59.1 → 59 | comparison |
| gemini/gemini-4-neon-high | 59.82 → 60 | 56.83 → 57 | AA |
| gemini/gemini-4-neon-low | 44.08 → 44 | 38.8 → 39 | AA |
| gemini/gemini-4-neon-medium | 54.91 → 55 | 50.51 → 51 | AA |
| gemini/gemini-helium | — | 54.76 → 55 | AA |
| gemini/gemini-helium-high | — | 49.81 → 50 | AA |
| gemini/gemini-helium-low | — | 25.11 → 25 | AA |
| gemini/gemini-helium-medium | — | 39.92 → 40 | AA |
| gemini/gemini-helium-minimal | — | 20.88 → 21 | comparison |
| gemini/gemini-pro-orchestrator-g1-pro | 54.07 → 54 | 56.83 → 57 | proxy |
| grok/grok-4-6-xhigh | 31.03 → 31 | — | withdrawn / no current score |
| grok/grok-4-7 | 35.37 → 35 | 34.01 → 34 | AA |
| grok/grok-4-7-high | 35.18 → 35 | 33.31 → 33 | AA |
| grok/grok-4-7-low | 31.13 → 31 | 27.81 → 28 | AA |
| grok/grok-4.6/high/reasoning | 31.03 → 31 | — | withdrawn / no current score |
| grok/grok-4.6/low/reasoning | 31.03 → 31 | — | withdrawn / no current score |
| grok/grok-4.6/medium/reasoning | 31.03 → 31 | — | withdrawn / no current score |
| muse/muse-ember-1-1 | — | 37.09 → 37 | comparison |
| muse/muse-spark-1-3 | 36.62 → 37 | — | withdrawn / no current score |
| muse/muse-wonder | — | 39.88 → 40 | comparison |
| muse/muse-wonder-full | — | 46.49 → 46 | comparison |
| muse/muse-wonder-high | — | 36.14 → 36 | comparison |

## Additional comparison coverage

The December 13 supplemental Muse extract included comparison tiers outside the old policy. A dash means the capture has no current score.

| Muse slug | Dec 13 supplemental v5.0.2 | Dec 19 v5.1 |
|---|---:|---:|
| muse-ember | 36.09 | — |
| muse-ember-1-1 | 40.76 | 37.09 |
| muse-ember-xhigh | 34.17 | — |
| muse-glimmer | 6.31 | — |
| muse-spark-1-3 | 36.62 | — |
| muse-spark-open | 24.88 | — |
| muse-wonder | 43.73 | 39.88 |
| muse-wonder-full | 49.93 | 46.49 |
| muse-wonder-high | 40.53 | 36.14 |
