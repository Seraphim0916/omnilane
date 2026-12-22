# Model and ceiling notes

AA v5.1, `aa-v5.1-2026-12-22-v1` (approved 2026-12-22). A model caller may delegate only at or below the lower of its own score and its inherited ceiling. Proof, subscription, executor, mode and exact effort still apply. Consult `omnilane list` for the effective order. A missing score denies model authority. Never substitute a retired family or a different effort.

| Family | Scored efforts and integer ceilings |
|---|---|
| claude / claude-fable-5-2 | max 62, xhigh 59, high 58, medium 54, low 51 |
| claude / claude-haiku-5-5 | max 34, xhigh 31, high 26, medium 22, low 17 |
| claude / claude-mythos-5-2 | max 62, xhigh 59, high 58, medium 54, low 51 |
| claude / claude-opus-5-5 | max 55, xhigh 54, high 48, medium 45, low 32 |
| claude / claude-opus-5-6 | max 65, xhigh 62, high 61, medium 59, low 59 |
| claude / claude-sonnet-5-5 | max 52, xhigh 46, high 38, medium 28, low 23 |
| claude / claude-sonnet-5-6 | max 59, xhigh 57, high 54, medium 49, low 46 |
| codex / gpt-6-luna | max 24, xhigh 21, high 19, medium 16, non-reasoning 9, low 9 |
| codex / gpt-6.1-terra | max 47, xhigh 41, high 38, medium 34, non-reasoning 28, low 25 |
| codex / gpt-6.2-sol | max 54, xhigh 52, high 51, medium 48, low 36 |
| codex / gpt-6.3-astra | max 61, xhigh 59, high 58, medium 54, low 39 |
| gemini / claude-opus-5-5 | high 48, medium 45, low 32 |
| gemini / claude-sonnet-5-5 | high 38, medium 28, low 23 |
| gemini / gemini-4-carbon | high 55, medium 53, low 50 |
| gemini / gemini-4-hydrogen | high 47, medium 36, low 22 |
| gemini / gemini-4-neon | high 57, medium 51, low 39 |
| gemini / gemini-helium | xhigh 55, high 50, medium 40, low 25 |
| grok / grok-4.7 | xhigh 34, high 33, low 28 |

The five Mythos 5.2 equivalents use Fable 5.2 at the same effort. Orchestrator is explicit-only with a target bound of 57. It grants no caller authority. Helium XHigh, High, Medium and Low passed CLI checks on one host. Helium Minimal is AA-only. Each routed Helium effort requires an exact successful probe before use, even for a human. Follow the lane order for proven Gemini selectors: Hydrogen High now precedes Helium High in `hardest-coding` and `hard-judgment`. Neon and Hydrogen XHigh remain comparison-only. Argon has no v5.1 score.

[Claude 5.6 scores and transport requirements](../../../docs/reports/aa-rebaseline-2026-12-22.md)
