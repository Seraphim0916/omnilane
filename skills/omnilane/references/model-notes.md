# Model and ceiling notes

- **Claude Fable 5.2:** leads hard-judgment (xhigh, then medium and low) and is
  the first fallback after the eleven `value` picks in hardest-coding (xhigh); it
  appears in no other lane. Claude Code 2.1.321 or later is required, and `fable`
  resolves to 5.2 only from 2.1.321. As the main model, at max, xhigh or high your
  ceiling is 65/62/62 and every lane row is reachable; hard-judgment starts on
  Fable 5.2 itself (same model, not a reason to self-execute), while hardest-coding
  and long-context start on GPT-6.2 Astra xhigh (62), consult starts on GPT-6.3
  Astra xhigh (62) and bulk-mechanical
  starts on GPT-6.2 Sol medium (52). At medium (56) hardest-coding starts at
  Carbon low (with Carbon proof) or Opus 5.5 high (without), bulk-mechanical at
  GPT-6.2 Sol medium, hard-judgment at Fable 5.2 medium, consult at GPT-6 Astra
  xhigh and long-context at GPT-6 Astra medium; at low (54) hardest-coding starts
  at Carbon low (with Carbon proof) or Opus 5.5 high (without), bulk-mechanical at
  GPT-6.2 Sol medium, hard-judgment at Fable 5.2 low and consult at Grok 4.7. The
  `vote` Claude voter is Fable 5.2 low.
- **Claude Opus 5.5:** third in ui-draft (high, right behind Carbon medium and Argon
  medium) and fourth in hardest-coding (high, right behind GPT-6.2 Astra xhigh and
  Carbon high/low, so first for ceilings 52–53 or hosts without Codex and Carbon
  proof); medium is sixth in hardest-coding, fifth in hard-judgment (`value` pick at
  ceiling 48) and the first Claude fallback in bulk-mechanical; xhigh is in the
  hardest-coding fallback tail, the Claude row in consult and a Claude rung of
  long-context; low is the eighth rung in ui-draft and the Claude fallback in
  live-search and fast-agentic. Running at medium your ceiling is 48:
  hardest-coding and hard-judgment start at Opus 5.5 medium itself, bulk-mechanical
  and fast-agentic at GPT-6.1 Sol medium, ui-draft at Argon medium (with Ultra proof)
  or GPT-6.1 Sol medium, and long-context at GPT-6.2 Sol low. Running at xhigh (58)
  hardest-coding starts at Carbon low (with Carbon proof) or Opus 5.5 high
  (without), bulk-mechanical at GPT-6.2 Sol medium, and hard-judgment at Fable 5.2
  medium. At xhigh, ui-draft starts on Carbon medium (58).
- **Claude Sonnet 5.5:** leads taste-final at xhigh, followed directly by high;
  `value` rungs of hardest-coding (xhigh, high) with medium and low in the fallback
  tail, Claude fallbacks in bulk-mechanical (high, medium), lower rungs of
  hard-judgment (medium, low), the Claude row in fast-agentic (medium) and
  long-context (low). It has
  no published visual result: keep it out of ui-draft and live-search. A host has
  to prove it with `omnilane resign` first; until then each chain serves the row
  right behind it.
- **Claude Fable 5.1:** xhigh is fourth in hard-judgment, behind the three Fable
  5.2 rows, with high, medium and low completing hard-judgment's `value` prefix
  after Opus 5.5 medium; high and low are `value` rungs of hardest-coding.
  Everywhere else a cheaper row is as good.
- **Claude Opus 5:** only max is still scored (44) and it is in no lane; select it
  explicitly as an independent reviewer. It no longer leads long-context.
- **Claude Haiku 5.5:** lower-ceiling fallback rows: high, medium and low in
  hardest-coding; low in bulk-mechanical; medium and low in triage; xhigh to low
  in taste-final; high to low in hard-judgment; medium and low in long-context.
  No fast-agentic or ui-draft placement. Haiku 4.5 stays only as the last
  low-ceiling / unproven-host fallback; max stays explicit-only.
- **Claude Sonnet 5:** unscored in v5.0.2 and in no lane; do not route to it.
- **GPT-6.3 Astra:** OpenAI's latest frontier reasoning model (`gpt-6.3-astra`;
  max 64, xhigh 62, high 61, medium 57, low 43; persistent 63 is comparison-only
  in `reference_configs` with no ordinary reasoning selector). xhigh leads
  consult (`score_raw` 62.17 vs GPT-6.2 Astra xhigh's 61.76), with high at #2 in
  consult for ceiling 61; while AA v5.0.2 leaves GPT-6.3 Astra Terminal-Bench 4.0,
  SciCode, HLE, Briefcase analytical/presentation Elo, mlcrOverall and per-effort
  TTFT unpublished, its four non-max rows (`xhigh`, `high`, `medium`, `low`) join
  the fallback chains of hardest-coding, bulk-mechanical (`low`), hard-judgment,
  taste-final, ui-draft (MMMU-Pro `0.877`/`0.872`/`0.857`/`0.855`), long-context
  and fast-agentic (`medium`/`low`, AutomationBench `0.723`/`0.648`). Max stays
  explicit-only; a host has to prove `gpt-6.3-astra` with `omnilane resign` first.
- **GPT-6.2 Astra:** OpenAI's frontier reasoning model (`gpt-6.2-astra`; max 62,
  xhigh 62, high 60, medium 57, low 46). xhigh leads hardest-coding and long-context
  and sits right behind GPT-6.3 Astra xhigh/high in consult (with high at #4 in
  consult for ceiling 60); low is the `value`
  pick at ceiling 46 in hardest-coding and #4 in bulk-mechanical; high, medium and
  low also serve as fallbacks in hard-judgment, taste-final, ui-draft, long-context
  and fast-agentic. It rejects `reasoning.effort: "none"`; max stays explicit-only.
  A host has to prove it with `omnilane resign` first.
- **GPT-6.2 Sol:** OpenAI's everyday coding and agentic model (`gpt-6.2-sol`;
  max 57, xhigh 56, high 55, medium 52, low 41). medium leads bulk-mechanical
  (TB4.0 0.561, 3.7 min/task, $405), low is #3 in long-context (ceiling 41–51) and
  #5 in bulk-mechanical, and xhigh/high/medium/low sit in the fallback chains of
  hardest-coding, hard-judgment, taste-final and fast-agentic (omitted from
  ui-draft while MMMU-Pro is unpublished). Rejects `none`; needs `omnilane resign`.
- **GPT-6 Astra:** #2 in long-context (medium, serving ceilings 52–61) and #3 in
  consult (xhigh, serving ceilings 55–59 and hosts not yet re-signed for 6.2); low
  remains a fallback in hard-judgment, long-context and fast-agentic (with medium),
  and xhigh is in the fallback tails of hardest-coding and taste-final. Resolve
  your real effort first; an explicit higher effort does not bypass the ceiling.
- **GPT-6.1 Sol:** leads fast-agentic (medium) and is #2 in bulk-mechanical (medium,
  serving ceilings 46–51); high, xhigh and medium are #4–#6 in ui-draft, low is #4
  in long-context, and xhigh/high/medium/low remain scored fallbacks across
  hardest-coding, bulk-mechanical, hard-judgment and taste-final. A host has to
  prove it with `omnilane resign` first.
- **GPT-6.1 Terra:** the value Codex rows below GPT-6.1 Sol: second and third in
  fast-agentic (medium, low), #3 and #6 in bulk-mechanical (high, medium,
  with low in the fallback tail), and rungs of
  hardest-coding, ui-draft and taste-final. It leads no lane. Max and the
  non-reasoning row are explicit-only. As a caller, the non-reasoning row has a
  ceiling of 30. No candidate meets that ceiling in consult, live-search or
  coding-overflow.
- **GPT-6 Luna:** high leads triage and is #5 in long-context (followed by low at
  #6); its other rows are low-ceiling tails of the coding, judgment, taste and UI
  lanes. Do not promote Luna's low price into correctness-critical work.
- **GPT-6 Sol / GPT-5.6 Terra / GPT-5.6 Luna:** only max is still scored (44, 32,
  24) and none is in a lane; GPT-5.6 Sol is unscored. Select them explicitly or
  not at all.
- **Grok 4.7:** first in live-search for native X/web search and in coding-overflow
  for Codex-quota relief, third in taste-final (`value` pick at high, with low at
  #16 in the fallback tail) and fifth (#5) in consult, and the Grok fallback tail of
  hardest-coding and hard-judgment (with low also ending bulk-mechanical, ui-draft
  and long-context). At high (ceiling 35) hardest-coding and hard-judgment start at
  Opus 5.5 low, bulk-mechanical at GPT-6.1 Sol low, and taste-final at Grok 4.7
  high itself. Grok 4.6 (xhigh 31) is in no lane. Verify API signatures and cited
  facts before shipping.
- **Gemini 4 Argon:** High (51) and Medium (48, added in `aa-v5.0.1-2026-11-17-v1`)
  are measured in v5.0.2 and selectable as `gemini-4-argon-high` and
  `gemini-4-argon-medium` on Antigravity with Google AI Ultra. High is in every lane
  except arbitrate, normally in the Gemini slot right before Hydrogen High and Flash;
  Medium is placed by `value` at #2 in ui-draft (right behind Carbon Medium) and sits
  after Hydrogen High and Neon High in hardest-coding's Gemini tail (so `--vendor gemini` at
  ceiling 51–53 keeps Argon High while ceiling 48–50 reaches Argon Medium ahead of
  Flash, requiring host transport proof on every path including the human exemption). UI/long-context Argon High
  placements provide access without claiming measured superiority. Grok remains
  first for native X search and Codex-quota relief; Argon is a generic-web
  fallback. `consult --vendor gemini` selects Argon without crossing vendors. Since
  2026-11-13 Gemini 4 Hydrogen High sits right after Argon in every lane that lists
  it. A successful host probe is required. Low remains unscored (bounded at 48 for explicit selection only).
- **Gemini 3.8 Flash:** the cross-vendor fallback after Argon (high 31, medium 30,
  low 22). Do not infer visual taste or controller authority from coding
  benchmarks.
- **Gemini 4 Carbon:** scored in the approved `aa-v5.0.1-2026-11-12-v1` snapshot
  (high 60, medium 58, low 54) and selectable as `gemini-4-carbon-high`, `-medium`
  or `-low` on Antigravity with Google AI Ultra (agy 1.5.5 lists it for Ultra/ADC
  sign-ins only). The selector strings are inferred from agy's effort-in-model-id
  convention, not published by Google; a host probe at `omnilane resign` confirms
  them. Without that proof Carbon is never dispatched, even under the human-operator
  exemption. The value rule puts high second and low third in hardest-coding
  (right behind GPT-6.2 Astra xhigh) and medium first in ui-draft; it is in no
  other lane. A host that has not proven
  it with `omnilane resign` skips it and selects as before.
- **Gemini 4 Hydrogen:** scored in the approved `aa-v5.0.1-2026-11-13-v1` snapshot
  (xhigh 54, high 51, medium 41, low 27); XHigh is comparison-only. Select `gemini-4-hydrogen-high`,
  `-medium` or `-low` (agy 1.5.7 listed all four on the build host on 2026-11-13).
  The value rule places none of them. High sits right after Argon High in every
  lane that lists Argon, so it serves hosts that cannot use Argon (Ultra only);
  it is not first, so every `--vendor gemini` call Argon serves today stays on
  Argon. A vendor pin never crosses vendors; it skips same-vendor rows this host
  has no proof for or that score above the caller's ceiling, and an explicit
  `--model` never moves. It leads no lane. Medium and low are explicit-only.
  Without host proof from `omnilane resign` it is never dispatched, even under the
  human-operator exemption; lanes then skip it and select as before.
- **Claude Mythos 5.2** 的五檔分數取自同檔 Fable，依序為 54、56、62、62、65。該主機須有 Mythos 自己的傳輸證明才能選它為目標。
- **Gemini 4 Neon：** 已核准快照 `aa-v5.0.2-2026-12-13-v1` 中 high 60、medium 55、low 44 參與評分；xhigh 62 僅保留比較，因 agy 拒絕 `gemini-4-neon-xhigh`。AA 無後綴 slug `gemini-4-neon` 對應該 XHigh 紀錄，不是可派工的模型別名。high 在十一條啟用車道接於 Hydrogen high 後，medium、low 僅供明確指定。11 條啟用車道的設定順位照舊，各主控套用分數上限後的首選見[本次比對](../../../docs/reports/aa-rebaseline-2026-12-01.md)。依本輪提供的官方資訊：2026-11-18 一般開放、100 萬脈絡、high 預設、Antigravity 付費訂閱可用。各檔均須主機傳輸證明，真人豁免也不跳過。`gemini-pro-orchestrator-neon` 無 AA 對應列，選單可見不代表模型呼叫端可依分數派工。
- **Gemini 3.1 Pro:** reference row only, kept for comparison: it has no approved
  local mapping, is in no lane and has no alias.
