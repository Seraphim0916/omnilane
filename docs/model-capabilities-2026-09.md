# Model capabilities — AA routing snapshots

## AA v5.0.2 (2026-12-13)

Current score snapshot `aa-v5.0.2-2026-12-13-v1` covers 120 scored configurations and 70 catalog aliases. [Astra, Muse and Grok scores](reports/aa-rebaseline-2026-12-13.md). Purpose-ordered `consult` leads with `codex gpt-6.3-astra xhigh` (followed by `gpt-6.3-astra high`), while value-lane heads are unchanged and the four non-max `gpt-6.3-astra` rows join the scored fallback chains.

## Previous AA v5.0.2（2026-12-01）

快照 `aa-v5.0.2-2026-12-01-v1` 收錄 115 列。比對 86 頁後，9 列派工分數取整後變動，另有 1 列僅供比較的分數變動。93 個主控與 11 條車道中，有 24 組的第一個可選模型改變。[逐列分數與車道差異](reports/aa-rebaseline-2026-12-01.md)

## Claude Mythos 5.2（2026-11-30）

五個推理強度沿用相同強度的 Fable 5.2 分數。快照 `aa-v5.0.1-2026-11-19-v3` 將五列標為估計值。逐檔來源、適用條件及主機驗證見[分數紀錄](reports/claude-mythos-5-2-scores.md)。

## Gemini XHigh transport correction (approved, 2026-11-19)

The approved v2 snapshot keeps the Hydrogen and Neon XHigh AA measurements for comparison only. The provider rejected both XHigh selectors, so neither is a dispatch score, alias, or transport-probe target. High, Medium, and Low remain separate probe candidates. See the [snapshot report](reports/aa-rebaseline-2026-11-19-v2.md).

## 已核准快照 — 2026-11-19 Gemini 4 Neon（v2）

`aa-v5.0.1-2026-11-19-v2` 已於 2026-11-19 核准：88 列實測、22 列推導分數、68 個別名、3 列比較資料。Neon high（60）、medium（55）、low（44）參與評分；Neon XHigh（61）與 Hydrogen XHigh（54）移到比較列。`merge --base` 保留舊抽取的量測、來源、衝突與回填證據；本次沒有重新擷取網頁。核准原話與雜湊見 [v2 快照報告](reports/aa-rebaseline-2026-11-19-v2.md)。

`value` 改前改後輸出完全相同。Neon 的 HLE、MMMU-Pro、長脈絡量測與 Briefcase 分項尚未公布，不據此調升首選；high 比照 Hydrogen 加在其後作通用備援，維持十二條車道首選與所有舊列的相對順序。medium／low 僅供明確指定；XHigh 僅作比較。`gemini-pro-orchestrator-neon` 只有 agy 選單證據，無 AA 列或內部組合證據，不套用舊 Orchestrator 代理分數。完整指令、分數、車道差異與驗收見 [Neon 報告](reports/neon-rebaseline-2026-11-19-REPORT.md)。

## 上一份快照 — 2026-11-19 Gemini 4 Neon（v1）

上一份已核准快照 `aa-v5.0.1-2026-11-19-v1` 有 90 列實測、22 列推導分數與 70 個別名，當時新增 Neon xhigh／high／medium／low 四列。v2 將 Hydrogen 與 Neon XHigh 移到比較資料，並移除兩個對應別名；此處保留 v1 作歷史紀錄。


## 只能明確指定的型號（2026-11-13 v2）

快照 `aa-v5.0.1-2026-11-13-v2` 保留 75 列實測，另有 23 列代理分數。Orchestrator 的 `gemini-pro-orchestrator-g1-pro` 取 max(`gemini/gemini-4-argon` high 50, `gemini/gemini-4-hydrogen` xhigh 54) = 54；這是代理分數，非 AA 實測。

低強度沒有實測時，產生器取同廠商、同型號較高強度中最低分數作上限（`score_source: upper-bound`、`bound_from`）。這不是品質分數，成立前提是同型號強度越低能力不會越高。Argon medium/low 上限均為 50；沒有較高計分列的未知型號仍拒絕。完整 22 列見 [B 節報告](reports/aa-orchestrator-2026-11-13.md)。

這些列只能明確指定，不進車道或效益排序；天花板與主機傳輸證明都要通過，真人豁免也不跳過傳輸閘。派工紀錄保留 Orchestrator 原始型號，不能區分內部哪段使用哪個模型。內部分工未經官方驗證；若本機變體日後換成 Carbon high（60），必須重新計算代理上限。

同版（0.63.0）一併依 `docs/reports/aa-v5.0.1-extract-2026-11-13.json` 重排全部車道：六條價值車道（`hardest-coding`、`bulk-mechanical`、`hard-judgment`、`taste-final`、`ui-draft`、`long-context`）前段直接採用下方 `aa_rebaseline.py value` 鏈，備援尾段保留未入選計分列的原本相對順序（其中 `bulk-mechanical` 首選由 `codex gpt-6.1-sol medium` 改為 `codex gpt-6.1-sol xhigh`）；`coding-overflow` 移除未計分的 `kimi`、`qwen`、`opencode`；`fast-agentic` 因 AA v5.0.1 未公布首字延遲（`first answer token (s)`）維持原順序；其餘用途車道維持不變。完整改前改後對照見 [2026-11-13 全車道重排報告](reports/aa-lane-rerank-2026-11-13.md)。以下 v1 段落為 Hydrogen 加入時的紀錄，下方 `Current lane measurements` 已同步為 0.63.0 最新 `routing.yaml` 順序。


The previous approved snapshot is **2026-11-18** `aa-v5.0.1-2026-11-18-v1` (86 measured rows plus 22 explicit-only derived bounds; [evidence](reports/aa-rebaseline-2026-11-18.md)), which adds OpenAI **GPT-6.2 Astra** (`gpt-6.2-astra`: max 62, xhigh 62, high 60, medium 57, low 46) and **GPT-6.2 Sol** (`gpt-6.2-sol`: max 57, xhigh 56, high 55, medium 53, low 41), moves `hardest-coding`, `long-context` and `consult` heads to `codex gpt-6.2-astra xhigh` and `bulk-mechanical`'s head to `codex gpt-6.2-sol medium`, and keeps all 76 prior measured rows and 22 derived bounds unchanged. It supersedes **2026-11-17** `aa-v5.0.1-2026-11-17-v1` (76 measured rows plus 22 explicit-only derived bounds; approved by the operator on 2026-11-17; [evidence](reports/aa-rebaseline-2026-11-17.md)), which scores `gemini/gemini-4-argon-medium` at 48 (`score_raw` 47.60, tightening `gemini-4-argon-low`'s upper bound from 50 to 48), places `gemini-4-argon-medium` at #2 in `ui-draft` via `aa_rebaseline.py value` and right after `gemini-4-hydrogen-high` in `hardest-coding`'s Gemini tail, and refreshes Carbon/Argon's `$2/$10` API pricing and Hydrogen xhigh's `mlcrOverall` (`0.211`). It supersedes **2026-11-13** `aa-v5.0.1-2026-11-13-v2` (75 measured rows plus 23 explicit-only
derived bounds, paired with the 0.63.0 full-lane `value` rerank; approved by the operator on 2026-11-14;
[evidence](reports/aa-rebaseline-2026-11-13-v2.md), [lane rerank](reports/aa-lane-rerank-2026-11-13.md)), superseding
earlier same-day `aa-v5.0.1-2026-11-13-v1` (Gemini 4 Hydrogen scored; approved on 2026-11-13; see its section below).
Every host re-signs with `omnilane resign` before new Carbon, Hydrogen, Orchestrator or upper-bound rows are
dispatchable there.

Before 2026-11-13 came **2026-11-12** `aa-v5.0.1-2026-11-12-v1` (Gemini 4 Carbon scored; approved by the
operator on 2026-11-12); see its section below. Before it came **2026-11-10**, snapshot `aa-v5.0.1-2026-11-10-v1` on AA Intelligence Index v5.0.1
(captured 2026-11-10; `docs/reports/aa-v5.0.1-extract-2026-11-10.json`). The operator approved it on 2026-11-10;
`routing.yaml` followed its LANES-501 "now" variant until the 2026-11-12/13 updates (historical section below). Every host re-signs with `omnilane resign` before
the new rows are dispatchable there.

The previous snapshot is **2026-10-28**, snapshot `aa-v4.3.2-2026-10-28-v1` (agy-hosted Claude added:
`gemini/claude-opus-5-5-{high,medium,low}` and `gemini/claude-sonnet-5-5-{high,medium,low}`, same AA rows as native Claude).
The operator approved it on 2026-10-28; no lane order changed and host transport proof is still required.
The previous snapshot `aa-v4.3.2-2026-10-27-v1` (GPT-6.1 Terra added) was approved on 2026-10-27;
the one before, `aa-v4.3.2-2026-10-18-v1`, on 2026-10-19.
Earlier sections are historical;
scores from v4.2 and older scales are not comparable with v4.3.2.
Full provenance, all field conflicts, and the complete diff are in
[the Haiku 5.5 evidence report](reports/aa-haiku-5-5-evidence-2026-10-08.md).

## Snapshot — 2026-11-13 (AA v5.0.1; Gemini 4 Hydrogen scored; approved 2026-11-13)

Snapshot `aa-v5.0.1-2026-11-13-v1` (approval status `approved`, 2026-11-13) rebuilds the approved 2026-11-12 registry and adds four
Gemini 4 Hydrogen rows. Google released Hydrogen as GA on 2026-11-12 (model id `gemini-4-hydrogen`). AA scores four
thinking levels, none estimated: xhigh 54 (AA's unsuffixed `gemini-4-hydrogen` page), high 51, medium 41, low 27
(raw 53.92, 50.79, 41.23, 26.89). On 2026-11-13 agy 1.5.7 on MacStudio listed `gemini-4-hydrogen-xhigh`, `-high`,
`-medium` and `-low`, and `gemini-4-hydrogen-low` answered a one-line prompt; the four rows use those selectors.
Every other row keeps its score, raw score and transport mapping.

The extract is `docs/reports/aa-v5.0.1-extract-2026-11-13.json`, made by `aa_rebaseline.py merge` from the 85
2026-11-10 pages (`docs/reports/aa-pages-2026-11-10/`) plus the four Hydrogen pages captured on 2026-11-13. The newer
pages refresh a few non-score fields of other models (minutes per task, display names, one Briefcase Elo, Carbon high's
mlcrOverall); no intelligence index changes and the value picks and lane measurements below are identical to those
computed from the 2026-11-10 extract.

No Hydrogen row has host transport proof yet. Like Carbon, Hydrogen rows need that proof even under the human-operator
exemption: an explicit Hydrogen selector is refused with `runtime-mapping-unverified` until `omnilane resign` probes it.

`aa_rebaseline.py value` places no Hydrogen row in any lane (fast-agentic computes no pick for any row while v5.0.1
publishes no time-to-first-token). Hydrogen High instead joins every lane that lists Argon High (all eleven except
arbitrate), right after it, so it serves hosts that cannot use Argon (Google AI Ultra only). It does not go first even
where it would win on the lane's measurement (taste-final, Briefcase overall Elo 1497 against 1485) or on index then
price (50.8 at $1.10 per million tokens blended against 50.4 at $2.94): after Argon, every `--vendor gemini` call
that Argon serves today still goes to Argon. A pin never crosses vendors; it skips same-vendor rows refused only at
the `target-transport` gate or only for scoring above the caller's ceiling, and every other refusal stops there
(`scripts/dispatch.sh` `resolve_chain`). When `2026-11-13-v1` added Hydrogen alone, no lane's first choice or first
Gemini row changed (this placement is an operator decision, not a value pick); in 0.63.0 (`aa-v5.0.1-2026-11-13-v2`)
the full-lane value rerank updates the six value lanes as shown in `Current lane measurements` below
(`bulk-mechanical`'s first choice becomes `codex gpt-6.1-sol xhigh`). Hydrogen xhigh, medium and low are in no lane.

Why `value` places no Hydrogen row: in hardest-coding a reachable row leads it on Terminal-Bench 4.0 by more than the near-tie band at every
Hydrogen ceiling (Carbon low at 54, Argon at 51). In bulk-mechanical Hydrogen xhigh is outside the band at 54 and does
not cost half as much as Carbon low; Hydrogen high is inside the band at 51, but cheaper GPT-6.1 Sol rows are too, and
the cheapest close row wins. AA publishes no HLE, MMMU-Pro or
mlcrOverall for it, so hard-judgment, ui-draft and long-context cannot place it; its Briefcase overall Elo is outside
taste-final's band.

### Value picks with Hydrogen

Generated by `python3 scripts/aa_rebaseline.py value --extract docs/reports/aa-v5.0.1-extract-2026-11-13.json`.

**hardest-coding** — Terminal-Bench 4.0, band 0.02; SciCode within 0.05; near-ties only

- gemini gemini-4-carbon high (score 60)
- gemini gemini-4-carbon low (score 54)
- claude claude-opus-5-5 high (score 52)
- claude claude-sonnet-5-5 xhigh (score 50)
- claude claude-opus-5-5 medium (score 48)
- claude claude-fable-5-1 high (score 47)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6.1-terra xhigh (score 45)
- claude claude-sonnet-5-5 high (score 42)
- claude claude-fable-5-1 low (score 39)

**bulk-mechanical** — Terminal-Bench 4.0, band 0.06; minutes / task within 2.0; wide band

- codex gpt-6.1-sol xhigh (score 52)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6.1-terra high (score 42)
- codex gpt-6.1-terra medium (score 38)
- ceiling 59: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 58: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 57: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 56: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 55: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 54: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 53: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 52: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 51: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 50: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 49: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 48: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 47: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 42: the chain gives codex/gpt-6-1-terra-high, the rule prefers codex/gpt-6-1-terra-medium

**hard-judgment** — HLE, band 0.02; Briefcase analytical Elo within 150; near-ties only

- claude claude-fable-5-2 xhigh (score 62)
- claude claude-fable-5-2 medium (score 56)
- claude claude-fable-5-2 low (score 54)
- claude claude-fable-5-1 xhigh (score 50)
- claude claude-opus-5-5 medium (score 48)
- claude claude-fable-5-1 high (score 47)
- claude claude-fable-5-1 medium (score 43)
- claude claude-fable-5-1 low (score 39)

**taste-final** — Briefcase overall Elo, band 30; Briefcase presentation Elo within 100; near-ties only

- claude claude-sonnet-5-5 xhigh (score 50)
- claude claude-sonnet-5-5 high (score 42)
- grok grok-4.7 high (score 35)

**ui-draft** — MMMU-Pro, band 0.01; Terminal-Bench 4.0 within 0.05; wide band

- gemini gemini-4-carbon medium (score 58)
- claude claude-opus-5-5 high (score 52)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol xhigh (score 52)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6.1-terra high (score 42)
- claude claude-opus-5-5 low (score 35)
- ceiling 56: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 55: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 54: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-xhigh
- ceiling 53: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-xhigh
- ceiling 52: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-xhigh
- ceiling 51: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 50: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 47: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 46: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high

**fast-agentic** — AutomationBench, band 0.03; minutes / task within 1.0; wide band


**long-context** — mlcrOverall, band 0.02; near-ties only

- codex gpt-6-astra medium (score 52)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6-astra low (score 43)
- codex gpt-6.1-sol low (score 35)
- codex gpt-6-luna high (score 21)
- codex gpt-6-luna low (score 10)
- ceiling 30: the chain gives codex/gpt-6-luna-high, the rule prefers codex/gpt-6-luna-low

### Hydrogen measurements

Generated from `docs/reports/aa-v5.0.1-extract-2026-11-13.json` with `aa_rebaseline.MEASURES`.

| config | score | index | Terminal-Bench 4.0 | SciCode | HLE | Briefcase overall Elo | Briefcase analytical Elo | MMMU-Pro | mlcrOverall | AutomationBench | knowledge (omniscience) | minutes / task | index run cost ($) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemini/gemini-4-hydrogen (xhigh) | 54 | 53.9 | 0.535 | not published | not published | 1567 | 1609 | not published | not published | 0.761 | 46.3 | 13.5 | 4086 |
| gemini/gemini-4-hydrogen-high (high) | 51 | 50.8 | 0.540 | not published | not published | 1497 | 1475 | not published | not published | 0.744 | 43.7 | 8.3 | 1768 |
| gemini/gemini-4-hydrogen-medium (medium) | 41 | 41.2 | 0.293 | not published | not published | 1296 | 1178 | not published | not published | 0.720 | 41.9 | 3.7 | 804 |
| gemini/gemini-4-hydrogen-low (low) | 27 | 26.9 | 0.066 | not published | not published | 947 | 737 | not published | not published | 0.605 | 36.1 | 1.3 | 332 |

### Current lane measurements

由 `python3 scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v5.0.2-extract-2026-12-13.json` 產生，對應已核准快照 `aa-v5.0.2-2026-12-13-v1`。

**hardest-coding**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6.2-astra xhigh | 62 | 0.641 | not published | not published | 2484 |
| 2 | gemini gemini-4-carbon-high | 60 | 0.652 | not published | not published | 8240 |
| 3 | gemini gemini-4-carbon-low | 54 | 0.626 | not published | not published | 5725 |
| 4 | claude claude-opus-5-5 high | 52 | 0.566 | 0.604 | not published | 2716 |
| 5 | claude claude-sonnet-5-5 xhigh | 50 | 0.571 | 0.573 | not published | 2902 |
| 6 | claude claude-opus-5-5 medium | 48 | 0.525 | 0.593 | not published | 2031 |
| 7 | claude claude-fable-5-1 high | 47 | 0.520 | 0.587 | not published | 6618 |
| 8 | codex gpt-6.2-astra low | 46 | 0.510 | not published | not published | 794 |
| 9 | codex gpt-6.1-terra xhigh | 45 | 0.465 | 0.534 | not published | 400 |
| 10 | claude claude-sonnet-5-5 high | 41 | 0.439 | 0.537 | not published | 1268 |
| 11 | claude claude-fable-5-1 low | 39 | 0.404 | 0.567 | not published | 3886 |
| 12 | claude claude-fable-5-2 xhigh | 62 | 0.616 | 0.656 | not published | 11742 |
| 13 | codex gpt-6.3-astra xhigh | 62 | not published | not published | not published | 2716 |
| 14 | codex gpt-6.3-astra high | 61 | not published | not published | not published | 1937 |
| 15 | codex gpt-6.2-astra high | 60 | 0.601 | not published | not published | 2007 |
| 16 | codex gpt-6.3-astra medium | 57 | not published | not published | not published | 1145 |
| 17 | codex gpt-6.2-astra medium | 57 | 0.586 | not published | not published | 1457 |
| 18 | codex gpt-6.2-sol high | 55 | 0.586 | not published | not published | 553 |
| 19 | codex gpt-6.2-sol xhigh | 56 | 0.561 | not published | not published | 698 |
| 20 | codex gpt-6.2-sol medium | 52 | 0.561 | not published | not published | 405 |
| 21 | codex gpt-6-astra xhigh | 55 | 0.596 | 0.557 | not published | 3746 |
| 22 | claude claude-opus-5-5 xhigh | 58 | 0.596 | 0.650 | not published | 4766 |
| 23 | codex gpt-6.1-sol xhigh | 52 | 0.540 | 0.557 | not published | 718 |
| 24 | codex gpt-6.1-sol high | 50 | 0.515 | 0.558 | not published | 573 |
| 25 | codex gpt-6.1-sol medium | 46 | 0.480 | 0.532 | not published | 389 |
| 26 | codex gpt-6.1-terra high | 43 | 0.419 | 0.516 | not published | 267 |
| 27 | codex gpt-6.3-astra low | 43 | not published | not published | not published | 662 |
| 28 | codex gpt-6.1-terra medium | 38 | 0.323 | 0.516 | not published | 190 |
| 29 | codex gpt-6.2-sol low | 41 | 0.379 | not published | not published | 224 |
| 30 | claude claude-opus-5-5 low | 35 | 0.313 | 0.586 | not published | 980 |
| 31 | codex gpt-6.1-sol low | 35 | 0.308 | 0.532 | not published | 238 |
| 32 | claude claude-sonnet-5-5 medium | 31 | 0.298 | 0.529 | not published | 679 |
| 33 | claude claude-haiku-5-5 high | 30 | 0.217 | 0.487 | not published | 121 |
| 34 | claude claude-sonnet-5-5 low | 26 | 0.207 | 0.491 | not published | 499 |
| 35 | codex gpt-6.1-terra low | 29 | 0.152 | 0.524 | not published | 111 |
| 36 | claude claude-haiku-5-5 medium | 25 | 0.152 | 0.490 | not published | 73 |
| 37 | claude claude-haiku-5-5 low | 19 | 0.126 | 0.492 | not published | 40 |
| 38 | codex gpt-6-luna xhigh | 23 | 0.081 | 0.517 | not published | 86 |
| 39 | codex gpt-6-luna high | 21 | 0.045 | 0.503 | not published | 63 |
| 40 | codex gpt-6-luna medium | 18 | 0.025 | 0.509 | not published | 40 |
| 41 | codex gpt-6-luna low | 10 | 0.000 | 0.469 | not published | 9 |
| 42 | claude claude-haiku-4-5 | 7 | 0.000 | 0.422 | not published | 541 |
| 43 | gemini gemini-4-argon-high | 51 | 0.571 | 0.618 | not published | 5687 |
| 44 | gemini gemini-4-hydrogen-high | 51 | 0.540 | not published | not published | 1768 |
| 45 | gemini gemini-4-neon-high | 60 | 0.616 | not published | not published | 3695 |
| 46 | gemini gemini-4-argon-medium | 48 | 0.551 | 0.589 | not published | 6214 |
| 47 | gemini gemini-3.8-flash-medium | 30 | 0.197 | 0.551 | not published | 1968 |
| 48 | grok grok-4.7 high | 35 | 0.247 | 0.578 | not published | 4722 |
| 49 | grok grok-4.7 low | 31 | 0.162 | 0.549 | not published | 2169 |

**bulk-mechanical**

| # | candidate | score | Terminal-Bench 4.0 | minutes / task | index run cost ($) |
|---|---|---|---|---|---|
| 1 | codex gpt-6.2-sol medium | 52 | 0.561 | 3.7 | 405 |
| 2 | codex gpt-6.1-sol medium | 46 | 0.480 | 4.4 | 389 |
| 3 | codex gpt-6.1-terra high | 43 | 0.419 | 4.2 | 267 |
| 4 | codex gpt-6.2-astra low | 46 | 0.510 | 2.2 | 794 |
| 5 | codex gpt-6.2-sol low | 41 | 0.379 | 1.6 | 224 |
| 6 | codex gpt-6.1-terra medium | 38 | 0.323 | 2.9 | 190 |
| 7 | codex gpt-6.2-sol xhigh | 56 | 0.561 | 6.3 | 698 |
| 8 | codex gpt-6.2-sol high | 55 | 0.586 | 5.5 | 553 |
| 9 | codex gpt-6.1-sol xhigh | 52 | 0.540 | 10.0 | 718 |
| 10 | codex gpt-6.1-sol high | 50 | 0.515 | 7.4 | 573 |
| 11 | codex gpt-6.3-astra low | 43 | not published | 1.0 | 662 |
| 12 | claude claude-opus-5-5 medium | 48 | 0.525 | 6.9 | 2031 |
| 13 | claude claude-sonnet-5-5 high | 41 | 0.439 | 7.0 | 1268 |
| 14 | codex gpt-6.1-sol low | 35 | 0.308 | 2.0 | 238 |
| 15 | claude claude-sonnet-5-5 medium | 31 | 0.298 | 3.7 | 679 |
| 16 | claude claude-haiku-5-5 low | 19 | 0.126 | 2.2 | 40 |
| 17 | codex gpt-6.1-terra low | 29 | 0.152 | 1.2 | 111 |
| 18 | codex gpt-6-luna low | 10 | 0.000 | 0.5 | 9 |
| 19 | claude claude-haiku-4-5 | 7 | 0.000 | 4.5 | 541 |
| 20 | gemini gemini-4-argon-high | 51 | 0.571 | 24.6 | 5687 |
| 21 | gemini gemini-4-hydrogen-high | 51 | 0.540 | 8.3 | 1768 |
| 22 | gemini gemini-4-neon-high | 60 | 0.616 | 15.3 | 3695 |
| 23 | gemini gemini-3.8-flash-medium | 30 | 0.197 | 13.4 | 1968 |
| 24 | grok grok-4.7 low | 31 | 0.162 | 9.6 | 2169 |

**triage**

| # | candidate | score | index | index run cost ($) | minutes / task |
|---|---|---|---|---|---|
| 1 | codex gpt-6-luna high | 21 | 21.5 | 63 | 4.4 |
| 2 | gemini gemini-4-argon-high | 51 | 50.5 | 5687 | 24.6 |
| 3 | gemini gemini-4-hydrogen-high | 51 | 51.0 | 1768 | 8.3 |
| 4 | gemini gemini-4-neon-high | 60 | 59.8 | 3695 | 15.3 |
| 5 | gemini gemini-3.8-flash-low | 22 | 22.5 | not published | not published |
| 6 | claude claude-haiku-5-5 medium | 25 | 24.6 | 73 | 4.1 |
| 7 | claude claude-haiku-5-5 low | 19 | 18.6 | 40 | 2.2 |
| 8 | claude claude-haiku-4-5 | 7 | 7.4 | 541 | 4.5 |

**hard-judgment**

| # | candidate | score | HLE | Briefcase analytical Elo | CritPt | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|---|
| 1 | claude claude-fable-5-2 xhigh | 62 | 0.689 | not published | 0.357 | not published | 11742 |
| 2 | claude claude-fable-5-2 medium | 56 | 0.619 | not published | 0.309 | not published | 3360 |
| 3 | claude claude-fable-5-2 low | 54 | 0.597 | not published | 0.294 | not published | 2862 |
| 4 | gemini gemini-4-argon-high | 51 | 0.571 | not published | 0.271 | not published | 5687 |
| 5 | gemini gemini-4-hydrogen-high | 51 | not published | not published | not published | not published | 1768 |
| 6 | gemini gemini-4-neon-high | 60 | not published | not published | not published | not published | 3695 |
| 7 | claude claude-fable-5-1 xhigh | 50 | 0.587 | not published | 0.311 | not published | 10097 |
| 8 | claude claude-opus-5-5 medium | 48 | 0.547 | not published | 0.277 | not published | 2031 |
| 9 | claude claude-fable-5-1 high | 47 | 0.559 | not published | 0.303 | not published | 6618 |
| 10 | claude claude-fable-5-1 medium | 43 | 0.538 | not published | 0.291 | not published | 4897 |
| 11 | claude claude-fable-5-1 low | 39 | 0.489 | not published | 0.277 | not published | 3886 |
| 12 | codex gpt-6.3-astra xhigh | 62 | not published | not published | not published | not published | 2716 |
| 13 | codex gpt-6.3-astra high | 61 | not published | not published | not published | not published | 1937 |
| 14 | codex gpt-6.2-astra xhigh | 62 | not published | not published | not published | not published | 2484 |
| 15 | codex gpt-6.2-astra high | 60 | not published | not published | not published | not published | 2007 |
| 16 | codex gpt-6.3-astra medium | 57 | not published | not published | not published | not published | 1145 |
| 17 | codex gpt-6.2-astra medium | 57 | not published | not published | not published | not published | 1457 |
| 18 | codex gpt-6.2-sol xhigh | 56 | not published | not published | not published | not published | 698 |
| 19 | codex gpt-6.2-sol high | 55 | not published | not published | not published | not published | 553 |
| 20 | codex gpt-6.1-sol xhigh | 52 | 0.526 | not published | 0.317 | not published | 718 |
| 21 | codex gpt-6.2-sol medium | 52 | not published | not published | not published | not published | 405 |
| 22 | codex gpt-6.1-sol medium | 46 | 0.499 | not published | 0.277 | not published | 389 |
| 23 | codex gpt-6.2-astra low | 46 | not published | not published | not published | not published | 794 |
| 24 | codex gpt-6.3-astra low | 43 | not published | not published | not published | not published | 662 |
| 25 | codex gpt-6-astra low | 43 | 0.492 | not published | 0.263 | not published | 1651 |
| 26 | claude claude-opus-5-5 low | 35 | 0.483 | not published | 0.177 | not published | 980 |
| 27 | codex gpt-6.2-sol low | 41 | not published | not published | not published | not published | 224 |
| 28 | codex gpt-6.1-sol low | 35 | 0.474 | not published | 0.249 | not published | 238 |
| 29 | gemini gemini-3.8-flash-high | 31 | 0.478 | not published | 0.183 | not published | 2390 |
| 30 | claude claude-sonnet-5-5 medium | 31 | 0.398 | not published | 0.169 | not published | 679 |
| 31 | gemini gemini-3.8-flash-medium | 30 | 0.421 | not published | 0.123 | not published | 1968 |
| 32 | claude claude-haiku-5-5 high | 30 | 0.373 | not published | 0.186 | not published | 121 |
| 33 | claude claude-sonnet-5-5 low | 26 | 0.362 | not published | 0.114 | not published | 499 |
| 34 | codex gpt-6-luna high | 21 | 0.329 | not published | 0.154 | not published | 63 |
| 35 | codex gpt-6-luna medium | 18 | 0.283 | not published | 0.106 | not published | 40 |
| 36 | codex gpt-6-luna low | 10 | 0.203 | not published | 0.026 | not published | 9 |
| 37 | claude claude-haiku-5-5 medium | 25 | 0.338 | not published | 0.129 | not published | 73 |
| 38 | claude claude-haiku-5-5 low | 19 | 0.270 | not published | 0.091 | not published | 40 |
| 39 | claude claude-haiku-4-5 | 7 | 0.104 | not published | 0.000 | not published | 541 |
| 40 | grok grok-4.7 high | 35 | 0.423 | not published | 0.180 | not published | 4722 |
| 41 | grok grok-4.7 low | 31 | 0.392 | not published | 0.134 | not published | 2169 |

**taste-final**

| # | candidate | score | Briefcase overall Elo | Briefcase presentation Elo | GDPval | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | claude claude-sonnet-5-5 xhigh | 50 | 1736 | not published | not published | 2902 |
| 2 | claude claude-sonnet-5-5 high | 41 | 1633 | not published | not published | 1268 |
| 3 | grok grok-4.7 high | 35 | 1629 | not published | not published | 4722 |
| 4 | codex gpt-6.3-astra xhigh | 62 | 1691 | not published | not published | 2716 |
| 5 | codex gpt-6.2-astra xhigh | 62 | 1593 | not published | not published | 2484 |
| 6 | codex gpt-6.2-sol xhigh | 56 | 1579 | not published | not published | 698 |
| 7 | codex gpt-6.3-astra high | 61 | 1646 | not published | not published | 1937 |
| 8 | codex gpt-6.2-astra high | 60 | 1569 | not published | not published | 2007 |
| 9 | codex gpt-6.2-sol high | 55 | 1541 | not published | not published | 553 |
| 10 | codex gpt-6.2-sol medium | 52 | 1494 | not published | not published | 405 |
| 11 | codex gpt-6.3-astra medium | 57 | 1489 | not published | not published | 1145 |
| 12 | codex gpt-6-astra xhigh | 55 | 1546 | not published | not published | 3746 |
| 13 | codex gpt-6.1-sol xhigh | 52 | 1508 | not published | not published | 718 |
| 14 | codex gpt-6.1-sol high | 50 | 1471 | not published | not published | 573 |
| 15 | codex gpt-6.1-sol medium | 46 | 1360 | not published | not published | 389 |
| 16 | codex gpt-6.1-terra xhigh | 45 | 1330 | not published | not published | 400 |
| 17 | codex gpt-6.3-astra low | 43 | 1169 | not published | not published | 662 |
| 18 | codex gpt-6.2-sol low | 41 | 1229 | not published | not published | 224 |
| 19 | claude claude-haiku-5-5 xhigh | 35 | 1522 | not published | not published | 193 |
| 20 | grok grok-4.7 low | 31 | 1491 | not published | not published | 2169 |
| 21 | claude claude-haiku-5-5 high | 30 | 1440 | not published | not published | 121 |
| 22 | claude claude-haiku-5-5 medium | 25 | 1364 | not published | not published | 73 |
| 23 | codex gpt-6-luna xhigh | 23 | 1234 | not published | not published | 86 |
| 24 | codex gpt-6-luna high | 21 | 1184 | not published | not published | 63 |
| 25 | codex gpt-6-luna medium | 18 | 1096 | not published | not published | 40 |
| 26 | codex gpt-6-luna low | 10 | 742 | not published | not published | 9 |
| 27 | claude claude-haiku-5-5 low | 19 | 1112 | not published | not published | 40 |
| 28 | claude claude-haiku-4-5 | 7 | 618 | not published | not published | 541 |
| 29 | gemini gemini-4-argon-high | 51 | 1484 | not published | not published | 5687 |
| 30 | gemini gemini-4-hydrogen-high | 51 | 1495 | not published | not published | 1768 |
| 31 | gemini gemini-4-neon-high | 60 | 1631 | not published | not published | 3695 |
| 32 | gemini gemini-3.8-flash-medium | 30 | 1184 | not published | not published | 1968 |

**consult**

| # | candidate | score | index | index run cost ($) |
|---|---|---|---|---|
| 1 | codex gpt-6.3-astra xhigh | 62 | 62.2 | 2716 |
| 2 | codex gpt-6.3-astra high | 61 | 61.1 | 1937 |
| 3 | codex gpt-6.2-astra xhigh | 62 | 61.8 | 2484 |
| 4 | codex gpt-6.2-astra high | 60 | 60.3 | 2007 |
| 5 | codex gpt-6-astra xhigh | 55 | 55.4 | 3746 |
| 6 | claude claude-opus-5-5 xhigh | 58 | 57.5 | 4766 |
| 7 | grok grok-4.7 high | 35 | 35.2 | 4722 |
| 8 | gemini gemini-4-argon-high | 51 | 50.5 | 5687 |
| 9 | gemini gemini-4-hydrogen-high | 51 | 51.0 | 1768 |
| 10 | gemini gemini-4-neon-high | 60 | 59.8 | 3695 |
| 11 | gemini gemini-3.8-flash-high | 31 | 30.7 | 2390 |

**ui-draft**

| # | candidate | score | MMMU-Pro | Terminal-Bench 4.0 | index run cost ($) |
|---|---|---|---|---|---|
| 1 | gemini gemini-4-carbon-medium | 58 | 0.892 | 0.606 | 5903 |
| 2 | gemini gemini-4-argon-medium | 48 | 0.883 | 0.551 | 6214 |
| 3 | claude claude-opus-5-5 high | 52 | 0.858 | 0.566 | 2716 |
| 4 | codex gpt-6.1-sol high | 50 | 0.849 | 0.515 | 573 |
| 5 | codex gpt-6.1-sol xhigh | 52 | 0.851 | 0.540 | 718 |
| 6 | codex gpt-6.1-sol medium | 46 | 0.839 | 0.480 | 389 |
| 7 | codex gpt-6.1-terra high | 43 | 0.838 | 0.419 | 267 |
| 8 | claude claude-opus-5-5 low | 35 | 0.847 | 0.313 | 980 |
| 9 | codex gpt-6.3-astra xhigh | 62 | 0.877 | not published | 2716 |
| 10 | codex gpt-6.2-astra xhigh | 62 | 0.879 | 0.641 | 2484 |
| 11 | codex gpt-6.2-astra high | 60 | 0.877 | 0.601 | 2007 |
| 12 | codex gpt-6.3-astra high | 61 | 0.872 | not published | 1937 |
| 13 | codex gpt-6.2-astra medium | 57 | 0.861 | 0.586 | 1457 |
| 14 | codex gpt-6.3-astra medium | 57 | 0.857 | not published | 1145 |
| 15 | claude claude-opus-5-5 medium | 48 | 0.857 | 0.525 | 2031 |
| 16 | codex gpt-6.3-astra low | 43 | 0.855 | not published | 662 |
| 17 | codex gpt-6.2-astra low | 46 | 0.851 | 0.510 | 794 |
| 18 | codex gpt-6.1-terra medium | 38 | 0.828 | 0.323 | 190 |
| 19 | codex gpt-6.1-sol low | 35 | 0.831 | 0.308 | 238 |
| 20 | gemini gemini-4-argon-high | 51 | not published | 0.571 | 5687 |
| 21 | gemini gemini-4-hydrogen-high | 51 | not published | 0.540 | 1768 |
| 22 | gemini gemini-4-neon-high | 60 | not published | 0.616 | 3695 |
| 23 | gemini gemini-3.8-flash-high | 31 | 0.856 | 0.197 | 2390 |
| 24 | codex gpt-6.1-terra low | 29 | 0.825 | 0.152 | 111 |
| 25 | codex gpt-6-luna xhigh | 23 | 0.797 | 0.081 | 86 |
| 26 | codex gpt-6-luna low | 10 | 0.760 | 0.000 | 9 |
| 27 | claude claude-haiku-4-5 | 7 | 0.586 | 0.000 | 541 |
| 28 | gemini gemini-3.8-flash-medium | 30 | 0.842 | 0.197 | 1968 |
| 29 | grok grok-4.7 low | 31 | 0.782 | 0.162 | 2169 |

**long-context**

| # | candidate | score | mlcrOverall | AA-LCR | index run cost ($) |
|---|---|---|---|---|---|
| 1 | codex gpt-6.2-astra xhigh | 62 | 0.378 | not published | 2484 |
| 2 | codex gpt-6-astra medium | 52 | 0.383 | 0.797 | 2638 |
| 3 | codex gpt-6.2-sol low | 41 | 0.322 | not published | 224 |
| 4 | codex gpt-6.1-sol low | 35 | 0.267 | 0.840 | 238 |
| 5 | codex gpt-6-luna xhigh | 23 | 0.206 | 0.800 | 86 |
| 6 | codex gpt-6-luna high | 21 | 0.194 | 0.793 | 63 |
| 7 | codex gpt-6-luna low | 10 | 0.189 | 0.740 | 9 |
| 8 | codex gpt-6.3-astra xhigh | 62 | not published | not published | 2716 |
| 9 | codex gpt-6.3-astra high | 61 | not published | not published | 1937 |
| 10 | codex gpt-6.2-astra high | 60 | 0.356 | not published | 2007 |
| 11 | codex gpt-6.2-sol xhigh | 56 | 0.350 | not published | 698 |
| 12 | codex gpt-6.2-sol high | 55 | 0.339 | not published | 553 |
| 13 | codex gpt-6.3-astra medium | 57 | not published | not published | 1145 |
| 14 | codex gpt-6.2-astra medium | 57 | 0.328 | not published | 1457 |
| 15 | codex gpt-6.1-sol medium | 46 | 0.322 | 0.833 | 389 |
| 16 | codex gpt-6.2-sol medium | 52 | 0.317 | not published | 405 |
| 17 | codex gpt-6.2-astra low | 46 | 0.306 | not published | 794 |
| 18 | codex gpt-6.3-astra low | 43 | not published | not published | 662 |
| 19 | codex gpt-6-astra low | 43 | 0.339 | 0.800 | 1651 |
| 20 | claude claude-opus-5-5 xhigh | 58 | 0.250 | 0.847 | 4766 |
| 21 | claude claude-opus-5-5 medium | 48 | 0.222 | 0.843 | 2031 |
| 22 | claude claude-sonnet-5-5 low | 26 | 0.194 | 0.760 | 499 |
| 23 | claude claude-haiku-5-5 medium | 25 | 0.161 | 0.773 | 73 |
| 24 | claude claude-haiku-5-5 low | 19 | 0.122 | 0.720 | 40 |
| 25 | claude claude-haiku-4-5 | 7 | 0.050 | 0.743 | 541 |
| 26 | gemini gemini-4-argon-high | 51 | 0.139 | 0.797 | 5687 |
| 27 | gemini gemini-4-hydrogen-high | 51 | 0.272 | not published | 1768 |
| 28 | gemini gemini-4-neon-high | 60 | 0.289 | not published | 3695 |
| 29 | gemini gemini-3.8-flash-medium | 30 | 0.128 | 0.840 | 1968 |
| 30 | grok grok-4.7 low | 31 | 0.211 | 0.800 | 2169 |

**fast-agentic**

| # | candidate | score | AutomationBench | minutes / task | first answer token (s) | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6.2-sol medium | 52 | 0.703 | 3.7 | not published | 405 |
| 2 | codex gpt-6.2-sol low | 41 | 0.632 | 1.6 | not published | 224 |
| 3 | codex gpt-6.1-sol medium | 46 | 0.626 | 4.4 | not published | 389 |
| 4 | codex gpt-6.1-terra medium | 38 | 0.578 | 2.9 | not published | 190 |
| 5 | codex gpt-6.1-terra low | 29 | 0.562 | 1.2 | not published | 111 |
| 6 | codex gpt-6-astra medium | 52 | 0.646 | 5.7 | not published | 2638 |
| 7 | codex gpt-6.1-sol low | 35 | 0.526 | 2.0 | not published | 238 |
| 8 | codex gpt-6-astra low | 43 | 0.591 | 3.0 | not published | 1651 |
| 9 | codex gpt-6.3-astra medium | 57 | 0.723 | 2.2 | not published | 1145 |
| 10 | codex gpt-6.3-astra low | 43 | 0.648 | 1.0 | not published | 662 |
| 11 | codex gpt-6.2-astra medium | 57 | 0.728 | 5.4 | not published | 1457 |
| 12 | codex gpt-6.2-astra low | 46 | 0.686 | 2.2 | not published | 794 |
| 13 | gemini gemini-4-argon-high | 51 | 0.775 | 24.6 | not published | 5687 |
| 14 | gemini gemini-4-hydrogen-high | 51 | 0.744 | 8.3 | not published | 1768 |
| 15 | gemini gemini-4-neon-high | 60 | 0.792 | 15.3 | not published | 3695 |
| 16 | gemini gemini-3.8-flash-medium | 30 | 0.609 | 13.4 | not published | 1968 |
| 17 | claude claude-sonnet-5-5 medium | 31 | 0.549 | 3.7 | not published | 679 |
| 18 | claude claude-opus-5-5 low | 35 | 0.529 | 2.9 | not published | 980 |

**live-search**

| # | candidate | score | knowledge (omniscience) | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 35 | 30.0 | not published | 4722 |
| 2 | gemini gemini-4-argon-high | 51 | 46.1 | not published | 5687 |
| 3 | gemini gemini-4-hydrogen-high | 51 | 43.7 | not published | 1768 |
| 4 | gemini gemini-4-neon-high | 60 | 53.8 | not published | 3695 |
| 5 | gemini gemini-3.8-flash-high | 31 | 23.3 | not published | 2390 |
| 6 | claude claude-opus-5-5 low | 35 | 39.0 | not published | 980 |

**coding-overflow**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 35 | 0.247 | 0.578 | 4722 |
| 2 | gemini gemini-4-argon-high | 51 | 0.571 | 0.618 | 5687 |
| 3 | gemini gemini-4-hydrogen-high | 51 | 0.540 | not published | 1768 |
| 4 | gemini gemini-4-neon-high | 60 | 0.616 | not published | 3695 |
| 5 | gemini gemini-3.8-flash-high | 31 | 0.197 | 0.566 | 2390 |

## Snapshot — 2026-11-12 (AA v5.0.1; Gemini 4 Carbon scored; approved 2026-11-12)

Snapshot `aa-v5.0.1-2026-11-12-v1` (approval status `approved`, 2026-11-12) rebuilds the approved 2026-11-10 registry from the
same capture, `docs/reports/aa-v5.0.1-extract-2026-11-10.json`, and moves Gemini 4 Carbon from
`reference_configs` into `scored_configs`. Google opened Carbon to Google AI Ultra subscribers in Antigravity on
2026-11-10, and agy 1.5.5 ships Low, Medium and High. The selectors `gemini-4-carbon-high`, `-medium` and `-low`
follow agy's effort-in-model-id convention (as for Argon and 3.8 Flash); Google publishes no CLI string, so these strings
are an inference until the host probe at `omnilane resign` confirms them. AA scores each effort, none estimated: high 60, medium 58,
low 54 (raw 60.03, 58.26, 54.22). Every other row keeps its score, raw score and transport mapping. A 2026-11-12
re-fetch of the three Carbon pages (`docs/reports/aa-v5.0.1-carbon-refetch-2026-11-12.json`) matches the capture on
score and price; only minutes per task moved and mlcrOverall appeared for high, so the capture is not re-taken.

This change obtained no Carbon host probe evidence (the host that built it has no Ultra or ADC access). Until
`omnilane resign` succeeds on a host with that access, Carbon rows are skipped there, even under the human-operator
exemption, and that host selects exactly as under the 2026-11-10 snapshot.

`routing.yaml` takes Carbon only where `aa_rebaseline.py value` places it: hardest-coding (high first, low for the
54–59 ceilings) and ui-draft (medium first). Every other rung, the Gemini family slots and the purpose-ordered lanes
are unchanged.

### Value picks with Carbon

Generated by `python3 scripts/aa_rebaseline.py value --extract docs/reports/aa-v5.0.1-extract-2026-11-10.json`.

**hardest-coding** — Terminal-Bench 4.0, band 0.02; SciCode within 0.05; near-ties only

- gemini gemini-4-carbon high (score 60)
- gemini gemini-4-carbon low (score 54)
- claude claude-opus-5-5 high (score 52)
- claude claude-sonnet-5-5 xhigh (score 50)
- claude claude-opus-5-5 medium (score 48)
- claude claude-fable-5-1 high (score 47)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6.1-terra xhigh (score 45)
- claude claude-sonnet-5-5 high (score 42)
- claude claude-fable-5-1 low (score 39)

**bulk-mechanical** — Terminal-Bench 4.0, band 0.06; minutes / task within 2.0; wide band

- codex gpt-6.1-sol xhigh (score 52)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6.1-terra high (score 42)
- codex gpt-6.1-terra medium (score 38)
- ceiling 59: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 58: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 57: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 56: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 55: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 54: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-high
- ceiling 53: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 52: the chain gives codex/gpt-6-1-sol-xhigh, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 51: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 50: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 49: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 48: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 47: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 42: the chain gives codex/gpt-6-1-terra-high, the rule prefers codex/gpt-6-1-terra-medium

**hard-judgment** — HLE, band 0.02; Briefcase analytical Elo within 150; near-ties only

- claude claude-fable-5-2 xhigh (score 62)
- claude claude-fable-5-2 medium (score 56)
- claude claude-fable-5-2 low (score 54)
- claude claude-fable-5-1 xhigh (score 50)
- claude claude-opus-5-5 medium (score 48)
- claude claude-fable-5-1 high (score 47)
- claude claude-fable-5-1 medium (score 43)
- claude claude-fable-5-1 low (score 39)

**taste-final** — Briefcase overall Elo, band 30; Briefcase presentation Elo within 100; near-ties only

- claude claude-sonnet-5-5 xhigh (score 50)
- claude claude-sonnet-5-5 high (score 42)
- grok grok-4.7 high (score 35)

**ui-draft** — MMMU-Pro, band 0.01; Terminal-Bench 4.0 within 0.05; wide band

- gemini gemini-4-carbon medium (score 58)
- claude claude-opus-5-5 high (score 52)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol xhigh (score 52)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6.1-terra high (score 42)
- claude claude-opus-5-5 low (score 35)
- ceiling 56: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 55: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 54: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-xhigh
- ceiling 53: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-xhigh
- ceiling 52: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-xhigh
- ceiling 51: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 50: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 47: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 46: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high

**fast-agentic** — AutomationBench, band 0.03; minutes / task within 1.0; wide band


**long-context** — mlcrOverall, band 0.02; near-ties only

- codex gpt-6-astra medium (score 52)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6-astra low (score 43)
- codex gpt-6.1-sol low (score 35)
- codex gpt-6-luna high (score 21)
- codex gpt-6-luna low (score 10)
- ceiling 30: the chain gives codex/gpt-6-luna-high, the rule prefers codex/gpt-6-luna-low

### Current lane measurements

Generated by `python3 scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v5.0.1-extract-2026-11-10.json`
against the updated `routing.yaml`.

**hardest-coding**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | gemini gemini-4-carbon-high | 60 | 0.652 | not published | not published | 8240 |
| 2 | gemini gemini-4-carbon-low | 54 | 0.626 | not published | not published | 5725 |
| 3 | claude claude-fable-5-2 xhigh | 62 | 0.616 | 0.656 | not published | 11742 |
| 4 | codex gpt-6-astra xhigh | 55 | 0.596 | 0.557 | not published | 3746 |
| 5 | claude claude-opus-5-5 xhigh | 57 | 0.596 | 0.650 | not published | 4766 |
| 6 | claude claude-opus-5-5 high | 52 | 0.566 | 0.604 | not published | 2716 |
| 7 | codex gpt-6.1-sol xhigh | 52 | 0.540 | 0.557 | not published | 718 |
| 8 | claude claude-sonnet-5-5 xhigh | 50 | 0.571 | 0.573 | not published | 2902 |
| 9 | codex gpt-6.1-sol high | 50 | 0.515 | 0.558 | not published | 573 |
| 10 | claude claude-opus-5-5 medium | 48 | 0.525 | 0.593 | not published | 2031 |
| 11 | claude claude-fable-5-1 high | 47 | 0.520 | 0.587 | not published | 6618 |
| 12 | codex gpt-6.1-sol medium | 46 | 0.480 | 0.532 | not published | 389 |
| 13 | codex gpt-6.1-terra xhigh | 45 | 0.465 | 0.534 | not published | 400 |
| 14 | claude claude-sonnet-5-5 high | 42 | 0.439 | 0.537 | not published | 1268 |
| 15 | codex gpt-6.1-terra high | 42 | 0.419 | 0.516 | not published | 267 |
| 16 | claude claude-fable-5-1 low | 39 | 0.404 | 0.567 | not published | 3886 |
| 17 | codex gpt-6.1-terra medium | 38 | 0.323 | 0.516 | not published | 190 |
| 18 | claude claude-opus-5-5 low | 35 | 0.313 | 0.586 | not published | 980 |
| 19 | codex gpt-6.1-sol low | 35 | 0.308 | 0.532 | not published | 238 |
| 20 | claude claude-sonnet-5-5 medium | 31 | 0.298 | 0.529 | not published | 679 |
| 21 | claude claude-haiku-5-5 high | 30 | 0.217 | 0.487 | not published | 121 |
| 22 | claude claude-sonnet-5-5 low | 26 | 0.207 | 0.491 | not published | 499 |
| 23 | codex gpt-6.1-terra low | 29 | 0.152 | 0.524 | not published | 111 |
| 24 | claude claude-haiku-5-5 medium | 25 | 0.152 | 0.490 | not published | 73 |
| 25 | claude claude-haiku-5-5 low | 19 | 0.126 | 0.492 | not published | 40 |
| 26 | codex gpt-6-luna xhigh | 23 | 0.081 | 0.517 | not published | 86 |
| 27 | codex gpt-6-luna high | 21 | 0.045 | 0.503 | not published | 63 |
| 28 | codex gpt-6-luna medium | 18 | 0.025 | 0.509 | not published | 40 |
| 29 | codex gpt-6-luna low | 10 | 0.000 | 0.469 | not published | 9 |
| 30 | claude claude-haiku-4-5 | 7 | 0.000 | 0.422 | not published | 541 |
| 31 | gemini gemini-4-argon-high | 50 | 0.571 | 0.618 | not published | 7620 |
| 32 | gemini gemini-3.8-flash-medium | 30 | 0.197 | 0.551 | not published | 4547 |
| 33 | grok grok-4.7 high | 35 | 0.247 | 0.578 | not published | 4722 |
| 34 | grok grok-4.7 low | 31 | 0.162 | 0.549 | not published | 2169 |

**bulk-mechanical**

| # | candidate | score | Terminal-Bench 4.0 | minutes / task | index run cost ($) |
|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 46 | 0.480 | 3.8 | 389 |
| 2 | claude claude-opus-5-5 medium | 48 | 0.525 | 7.1 | 2031 |
| 3 | codex gpt-6.1-terra high | 42 | 0.419 | 4.0 | 267 |
| 4 | claude claude-sonnet-5-5 high | 42 | 0.439 | 7.1 | 1268 |
| 5 | codex gpt-6.1-terra medium | 38 | 0.323 | 2.6 | 190 |
| 6 | codex gpt-6.1-sol low | 35 | 0.308 | 1.8 | 238 |
| 7 | claude claude-sonnet-5-5 medium | 31 | 0.298 | 3.7 | 679 |
| 8 | claude claude-haiku-5-5 low | 19 | 0.126 | 2.1 | 40 |
| 9 | codex gpt-6.1-terra low | 29 | 0.152 | 1.1 | 111 |
| 10 | codex gpt-6-luna low | 10 | 0.000 | 0.6 | 9 |
| 11 | claude claude-haiku-4-5 | 7 | 0.000 | 3.9 | 541 |
| 12 | gemini gemini-4-argon-high | 50 | 0.571 | 29.1 | 7620 |
| 13 | gemini gemini-3.8-flash-medium | 30 | 0.197 | 12.2 | 4547 |
| 14 | grok grok-4.7 low | 31 | 0.162 | 10.8 | 2169 |

**triage**

| # | candidate | score | index | index run cost ($) | minutes / task |
|---|---|---|---|---|---|
| 1 | codex gpt-6-luna high | 21 | 21.4 | 63 | 5.6 |
| 2 | gemini gemini-4-argon-high | 50 | 50.4 | 7620 | 29.1 |
| 3 | gemini gemini-3.8-flash-low | 23 | 22.5 | not published | not published |
| 4 | claude claude-haiku-5-5 medium | 25 | 24.6 | 73 | 4.1 |
| 5 | claude claude-haiku-5-5 low | 19 | 18.6 | 40 | 2.1 |
| 6 | claude claude-haiku-4-5 | 7 | 7.4 | 541 | 3.9 |

**hard-judgment**

| # | candidate | score | HLE | Briefcase analytical Elo | CritPt | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|---|
| 1 | claude claude-fable-5-2 xhigh | 62 | 0.689 | 1927 | 0.357 | not published | 11742 |
| 2 | claude claude-fable-5-2 medium | 56 | 0.619 | 1786 | 0.309 | not published | 3360 |
| 3 | claude claude-fable-5-2 low | 54 | 0.597 | 1731 | 0.294 | not published | 2862 |
| 4 | claude claude-fable-5-1 xhigh | 50 | 0.587 | 1914 | 0.311 | not published | 10097 |
| 5 | codex gpt-6.1-sol xhigh | 52 | 0.526 | 1691 | 0.317 | not published | 718 |
| 6 | gemini gemini-4-argon-high | 50 | 0.571 | 1553 | 0.271 | not published | 7620 |
| 7 | claude claude-opus-5-5 medium | 48 | 0.547 | 1858 | 0.277 | not published | 2031 |
| 8 | claude claude-fable-5-1 high | 47 | 0.559 | 1825 | 0.303 | not published | 6618 |
| 9 | claude claude-fable-5-1 medium | 43 | 0.538 | 1761 | 0.291 | not published | 4897 |
| 10 | codex gpt-6.1-sol medium | 46 | 0.499 | 1536 | 0.277 | not published | 389 |
| 11 | codex gpt-6-astra low | 43 | 0.492 | 1398 | 0.263 | not published | 1651 |
| 12 | claude claude-fable-5-1 low | 39 | 0.489 | 1700 | 0.277 | not published | 3886 |
| 13 | claude claude-opus-5-5 low | 35 | 0.483 | 1433 | 0.177 | not published | 980 |
| 14 | codex gpt-6.1-sol low | 35 | 0.474 | 1240 | 0.249 | not published | 238 |
| 15 | gemini gemini-3.8-flash-high | 31 | 0.478 | 1136 | 0.183 | not published | 5764 |
| 16 | claude claude-sonnet-5-5 medium | 31 | 0.398 | 1643 | 0.169 | not published | 679 |
| 17 | gemini gemini-3.8-flash-medium | 30 | 0.421 | 1106 | 0.123 | not published | 4547 |
| 18 | claude claude-haiku-5-5 high | 30 | 0.373 | 1688 | 0.186 | not published | 121 |
| 19 | claude claude-sonnet-5-5 low | 26 | 0.362 | 1434 | 0.114 | not published | 499 |
| 20 | codex gpt-6-luna high | 21 | 0.329 | 1176 | 0.154 | not published | 63 |
| 21 | codex gpt-6-luna medium | 18 | 0.283 | 1060 | 0.106 | not published | 40 |
| 22 | codex gpt-6-luna low | 10 | 0.203 | 653 | 0.026 | not published | 9 |
| 23 | claude claude-haiku-5-5 medium | 25 | 0.338 | 1586 | 0.129 | not published | 73 |
| 24 | claude claude-haiku-5-5 low | 19 | 0.270 | 1225 | 0.091 | not published | 40 |
| 25 | claude claude-haiku-4-5 | 7 | 0.104 | 448 | 0.000 | not published | 541 |
| 26 | grok grok-4.7 high | 35 | 0.423 | 1914 | 0.180 | not published | 4722 |
| 27 | grok grok-4.7 low | 31 | 0.392 | 1720 | 0.134 | not published | 2169 |

**taste-final**

| # | candidate | score | Briefcase overall Elo | Briefcase presentation Elo | GDPval | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | claude claude-sonnet-5-5 xhigh | 50 | 1742 | 1650 | not published | 2902 |
| 2 | codex gpt-6-astra xhigh | 55 | 1544 | 1524 | not published | 3746 |
| 3 | codex gpt-6.1-sol xhigh | 52 | 1503 | 1435 | not published | 718 |
| 4 | codex gpt-6.1-sol high | 50 | 1469 | 1388 | not published | 573 |
| 5 | claude claude-sonnet-5-5 high | 42 | 1634 | 1491 | not published | 1268 |
| 6 | codex gpt-6.1-sol medium | 46 | 1360 | 1265 | not published | 389 |
| 7 | codex gpt-6.1-terra xhigh | 45 | 1333 | 1374 | not published | 400 |
| 8 | grok grok-4.7 high | 35 | 1629 | 1512 | not published | 4722 |
| 9 | claude claude-haiku-5-5 xhigh | 35 | 1523 | 1391 | not published | 193 |
| 10 | grok grok-4.7 low | 31 | 1493 | 1400 | not published | 2169 |
| 11 | claude claude-haiku-5-5 high | 30 | 1441 | 1308 | not published | 121 |
| 12 | claude claude-haiku-5-5 medium | 25 | 1367 | 1224 | not published | 73 |
| 13 | codex gpt-6-luna xhigh | 23 | 1235 | 1332 | not published | 86 |
| 14 | codex gpt-6-luna high | 21 | 1187 | 1298 | not published | 63 |
| 15 | codex gpt-6-luna medium | 18 | 1096 | 1191 | not published | 40 |
| 16 | codex gpt-6-luna low | 10 | 740 | 776 | not published | 9 |
| 17 | claude claude-haiku-5-5 low | 19 | 1114 | 994 | not published | 40 |
| 18 | claude claude-haiku-4-5 | 7 | 616 | 674 | not published | 541 |
| 19 | gemini gemini-4-argon-high | 50 | 1485 | 1307 | not published | 7620 |
| 20 | gemini gemini-3.8-flash-medium | 30 | 1183 | 1197 | not published | 4547 |

**consult**

| # | candidate | score | index | index run cost ($) |
|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 55 | 55.3 | 3746 |
| 2 | claude claude-opus-5-5 xhigh | 57 | 57.4 | 4766 |
| 3 | grok grok-4.7 high | 35 | 35.2 | 4722 |
| 4 | gemini gemini-4-argon-high | 50 | 50.4 | 7620 |
| 5 | gemini gemini-3.8-flash-high | 31 | 30.8 | 5764 |

**ui-draft**

| # | candidate | score | MMMU-Pro | Terminal-Bench 4.0 | index run cost ($) |
|---|---|---|---|---|---|
| 1 | gemini gemini-4-carbon-medium | 58 | 0.892 | 0.606 | 5903 |
| 2 | claude claude-opus-5-5 high | 52 | 0.858 | 0.566 | 2716 |
| 3 | codex gpt-6.1-sol xhigh | 52 | 0.851 | 0.540 | 718 |
| 4 | codex gpt-6.1-sol medium | 46 | 0.839 | 0.480 | 389 |
| 5 | claude claude-opus-5-5 medium | 48 | 0.857 | 0.525 | 2031 |
| 6 | codex gpt-6.1-terra high | 42 | 0.838 | 0.419 | 267 |
| 7 | claude claude-opus-5-5 low | 35 | 0.847 | 0.313 | 980 |
| 8 | codex gpt-6.1-terra medium | 38 | 0.828 | 0.323 | 190 |
| 9 | codex gpt-6.1-sol low | 35 | 0.831 | 0.308 | 238 |
| 10 | gemini gemini-4-argon-high | 50 | not published | 0.571 | 7620 |
| 11 | gemini gemini-3.8-flash-high | 31 | 0.856 | 0.197 | 5764 |
| 12 | codex gpt-6.1-terra low | 29 | 0.825 | 0.152 | 111 |
| 13 | codex gpt-6-luna xhigh | 23 | 0.797 | 0.081 | 86 |
| 14 | codex gpt-6-luna low | 10 | 0.760 | 0.000 | 9 |
| 15 | claude claude-haiku-4-5 | 7 | 0.586 | 0.000 | 541 |
| 16 | gemini gemini-3.8-flash-medium | 30 | 0.842 | 0.197 | 4547 |
| 17 | grok grok-4.7 low | 31 | 0.782 | 0.162 | 2169 |

**long-context**

| # | candidate | score | mlcrOverall | AA-LCR | index run cost ($) |
|---|---|---|---|---|---|
| 1 | codex gpt-6-astra medium | 52 | 0.383 | 0.797 | 2638 |
| 2 | codex gpt-6.1-sol medium | 46 | 0.322 | 0.833 | 389 |
| 3 | codex gpt-6-astra low | 43 | 0.339 | 0.800 | 1651 |
| 4 | codex gpt-6.1-sol low | 35 | 0.267 | 0.840 | 238 |
| 5 | codex gpt-6-luna low | 10 | 0.189 | 0.740 | 9 |
| 6 | claude claude-opus-5-5 xhigh | 57 | 0.250 | 0.847 | 4766 |
| 7 | claude claude-opus-5-5 medium | 48 | 0.222 | 0.843 | 2031 |
| 8 | claude claude-sonnet-5-5 low | 26 | 0.194 | 0.760 | 499 |
| 9 | claude claude-haiku-5-5 medium | 25 | 0.161 | 0.773 | 73 |
| 10 | claude claude-haiku-5-5 low | 19 | 0.122 | 0.720 | 40 |
| 11 | claude claude-haiku-4-5 | 7 | 0.050 | 0.743 | 541 |
| 12 | gemini gemini-4-argon-high | 50 | 0.139 | 0.797 | 7620 |
| 13 | gemini gemini-3.8-flash-medium | 30 | 0.128 | 0.840 | 4547 |
| 14 | grok grok-4.7 low | 31 | 0.211 | 0.800 | 2169 |

**fast-agentic**

| # | candidate | score | AutomationBench | minutes / task | first answer token (s) | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 46 | 0.626 | 3.8 | not published | 389 |
| 2 | codex gpt-6.1-terra medium | 38 | 0.578 | 2.6 | not published | 190 |
| 3 | codex gpt-6.1-terra low | 29 | 0.562 | 1.1 | not published | 111 |
| 4 | codex gpt-6-astra medium | 52 | 0.646 | 6.9 | not published | 2638 |
| 5 | codex gpt-6.1-sol low | 35 | 0.526 | 1.8 | not published | 238 |
| 6 | codex gpt-6-astra low | 43 | 0.591 | 3.8 | not published | 1651 |
| 7 | gemini gemini-4-argon-high | 50 | 0.775 | 29.1 | not published | 7620 |
| 8 | gemini gemini-3.8-flash-medium | 30 | 0.609 | 12.2 | not published | 4547 |
| 9 | claude claude-sonnet-5-5 medium | 31 | 0.549 | 3.7 | not published | 679 |
| 10 | claude claude-opus-5-5 low | 35 | 0.529 | 3.0 | not published | 980 |

**live-search**

| # | candidate | score | knowledge (omniscience) | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 35 | 30.0 | not published | 4722 |
| 2 | gemini gemini-4-argon-high | 50 | 46.1 | not published | 7620 |
| 3 | gemini gemini-3.8-flash-high | 31 | 23.3 | not published | 5764 |
| 4 | claude claude-opus-5-5 low | 35 | 39.0 | not published | 980 |

**coding-overflow**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 35 | 0.247 | 0.578 | 4722 |
| 2 | gemini gemini-4-argon-high | 50 | 0.571 | 0.618 | 7620 |
| 3 | gemini gemini-3.8-flash-high | 31 | 0.197 | 0.566 | 5764 |
| 4 | kimi kimi-code/k3 | not scored | — | — | — |
| 5 | qwen qwen3.8-max | not scored | — | — | — |
| 6 | opencode - | not scored | — | — | — |

## Approved snapshot — 2026-11-10 (AA v5.0.1; Claude Fable 5.2 added; routing re-ranked; approved 2026-11-10)

Baseline: AA Intelligence Index **v5.0.1**, captured 2026-11-10, snapshot
`aa-v5.0.1-2026-11-10-v1` (approval status `approved`, by the operator on 2026-11-10). Scores on v5.0.1 are not
comparable with v4.3.2; the whole table moved down (for example GPT-6 Luna high and
Claude Haiku 5.5 both fell), so compare rows only within one snapshot.

Claude Fable 5.2 is scored on all five efforts, none estimated: max 65, xhigh 62,
high 62, medium 56, low 54 (rounded). It joins the `configure.sh` Claude menu and the
catalog inventory.

`routing.yaml` applies the LANES-501 "now" variant
(`~/.openclaw/staging/2026-11-10-aa-501/LANES.md`, operator-directed on 2026-11-10):

- Every candidate the snapshot no longer scores is removed (18 positions, 10 targets).
  Only `kimi`, `qwen` and `opencode` stay unscored; they are outside AA, as under v4.3.2.
- First choices that change: `hardest-coding` GPT-6 Astra xhigh -> Claude Fable 5.2
  xhigh (Terminal-Bench 4.0 lead just outside the strict near-tie band, at about three
  times the index run cost); `hard-judgment` Claude Opus 5.5 xhigh -> Claude Fable 5.2
  xhigh (HLE); `long-context` Claude Opus 5 high (no longer scored) -> GPT-6 Astra medium
  (mlcrOverall), the Codex-family move this document forecast on 2026-10-27.
- The other eight first choices are unchanged.
- Chains are ordered from the `value` picks below and then arranged by a per-ceiling
  search so that both an all-vendor host and each single-vendor host get the rule's pick
  at as many ceilings as possible; single-vendor tails now run down to the lowest
  ceilings, so some chains are longer (`hardest-coding` has 32 candidates). The search is
  LANES-501's, not an `aa_rebaseline.py` subcommand yet.
- `fast-agentic`: v5.0.1 publishes no time-to-first-token, so `value` returns no picks
  for this lane. Its order is kept and only the unscored GPT-6 Sol low row is removed;
  the latency gate is suspended pending an operator decision.
- `triage`, `consult`, `live-search` and `coding-overflow` are not value lanes; they only
  lose unscored rows. Fable 5.2 is kept out of `consult` because `--vendor claude consult`
  would then refuse callers below its score.
- Gemini 4 Carbon is kept only as a reference row (scored, but with no dispatchable alias), so it is in
  no chain and no menu until its transport is proven.
- Vote children (`aa_vote_child_spec` in `scripts/dispatch.sh`, `voter_spec` in
  `scripts/runners/run-vote.sh`): the Claude voter moves from Claude Fable 5.1 xhigh (50) to
  Fable 5.2 low (54), so callers with a ceiling of 50–52 lose the Claude voter; the Grok voter
  moves from `grok-4.6 -` (resolves to the unproven `grok-4-6-xhigh` row, so every panel with
  Grok was refused) to `grok-4.7 high` (35), which callers with a ceiling of 35 or more can seat.
  Codex stays GPT-6 Astra xhigh and Gemini stays 3.8 Flash medium.

Transport: every host needs `omnilane resign` after the snapshot is approved and merged;
Fable 5.2 rows are skipped on a host that has not proven them.

### Computed value picks

Generated by `python3 scripts/aa_rebaseline.py value --extract docs/reports/aa-v5.0.1-extract-2026-11-10.json`.

**hardest-coding** — Terminal-Bench 4.0, band 0.02; SciCode within 0.05; near-ties only

- claude claude-fable-5-2 xhigh (score 62)
- codex gpt-6-astra xhigh (score 55)
- claude claude-opus-5-5 high (score 52)
- claude claude-sonnet-5-5 xhigh (score 50)
- claude claude-opus-5-5 medium (score 48)
- claude claude-fable-5-1 high (score 47)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6.1-terra xhigh (score 45)
- claude claude-sonnet-5-5 high (score 42)
- claude claude-fable-5-1 low (score 39)

**bulk-mechanical** — Terminal-Bench 4.0, band 0.06; minutes / task within 2.0; wide band

- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6.1-terra high (score 42)
- codex gpt-6.1-terra medium (score 38)
- ceiling 61: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 60: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 59: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 58: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 57: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 56: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 55: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 54: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 53: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 52: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 51: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 50: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 49: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 48: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 47: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 42: the chain gives codex/gpt-6-1-terra-high, the rule prefers codex/gpt-6-1-terra-medium

**hard-judgment** — HLE, band 0.02; Briefcase analytical Elo within 150; near-ties only

- claude claude-fable-5-2 xhigh (score 62)
- claude claude-fable-5-2 medium (score 56)
- claude claude-fable-5-2 low (score 54)
- claude claude-fable-5-1 xhigh (score 50)
- claude claude-opus-5-5 medium (score 48)
- claude claude-fable-5-1 high (score 47)
- claude claude-fable-5-1 medium (score 43)
- claude claude-fable-5-1 low (score 39)

**taste-final** — Briefcase overall Elo, band 30; Briefcase presentation Elo within 100; near-ties only

- claude claude-sonnet-5-5 xhigh (score 50)
- claude claude-sonnet-5-5 high (score 42)
- grok grok-4.7 high (score 35)

**ui-draft** — MMMU-Pro, band 0.01; Terminal-Bench 4.0 within 0.05; wide band

- claude claude-opus-5-5 high (score 52)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol xhigh (score 52)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6.1-terra high (score 42)
- claude claude-opus-5-5 low (score 35)
- ceiling 56: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 55: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 54: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-xhigh
- ceiling 53: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-xhigh
- ceiling 52: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-xhigh
- ceiling 51: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 50: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 47: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 46: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high

**fast-agentic** — AutomationBench, band 0.03; minutes / task within 1.0; wide band


**long-context** — mlcrOverall, band 0.02; near-ties only

- codex gpt-6-astra medium (score 52)
- codex gpt-6.1-sol medium (score 46)
- codex gpt-6-astra low (score 43)
- codex gpt-6.1-sol low (score 35)
- codex gpt-6-luna high (score 21)
- codex gpt-6-luna low (score 10)
- ceiling 30: the chain gives codex/gpt-6-luna-high, the rule prefers codex/gpt-6-luna-low

### Current lane measurements

Generated by `python3 scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v5.0.1-extract-2026-11-10.json`
against the re-ranked `routing.yaml`.

**hardest-coding**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | claude claude-fable-5-2 xhigh | 62 | 0.616 | 0.656 | not published | 11742 |
| 2 | codex gpt-6-astra xhigh | 55 | 0.596 | 0.557 | not published | 3746 |
| 3 | claude claude-opus-5-5 xhigh | 57 | 0.596 | 0.650 | not published | 4766 |
| 4 | claude claude-opus-5-5 high | 52 | 0.566 | 0.604 | not published | 2716 |
| 5 | codex gpt-6.1-sol xhigh | 52 | 0.540 | 0.557 | not published | 718 |
| 6 | claude claude-sonnet-5-5 xhigh | 50 | 0.571 | 0.573 | not published | 2902 |
| 7 | codex gpt-6.1-sol high | 50 | 0.515 | 0.558 | not published | 573 |
| 8 | claude claude-opus-5-5 medium | 48 | 0.525 | 0.593 | not published | 2031 |
| 9 | claude claude-fable-5-1 high | 47 | 0.520 | 0.587 | not published | 6618 |
| 10 | codex gpt-6.1-sol medium | 46 | 0.480 | 0.532 | not published | 389 |
| 11 | codex gpt-6.1-terra xhigh | 45 | 0.465 | 0.534 | not published | 400 |
| 12 | claude claude-sonnet-5-5 high | 42 | 0.439 | 0.537 | not published | 1268 |
| 13 | codex gpt-6.1-terra high | 42 | 0.419 | 0.516 | not published | 267 |
| 14 | claude claude-fable-5-1 low | 39 | 0.404 | 0.567 | not published | 3886 |
| 15 | codex gpt-6.1-terra medium | 38 | 0.323 | 0.516 | not published | 190 |
| 16 | claude claude-opus-5-5 low | 35 | 0.313 | 0.586 | not published | 980 |
| 17 | codex gpt-6.1-sol low | 35 | 0.308 | 0.532 | not published | 238 |
| 18 | claude claude-sonnet-5-5 medium | 31 | 0.298 | 0.529 | not published | 679 |
| 19 | claude claude-haiku-5-5 high | 30 | 0.217 | 0.487 | not published | 121 |
| 20 | claude claude-sonnet-5-5 low | 26 | 0.207 | 0.491 | not published | 499 |
| 21 | codex gpt-6.1-terra low | 29 | 0.152 | 0.524 | not published | 111 |
| 22 | claude claude-haiku-5-5 medium | 25 | 0.152 | 0.490 | not published | 73 |
| 23 | claude claude-haiku-5-5 low | 19 | 0.126 | 0.492 | not published | 40 |
| 24 | codex gpt-6-luna xhigh | 23 | 0.081 | 0.517 | not published | 86 |
| 25 | codex gpt-6-luna high | 21 | 0.045 | 0.503 | not published | 63 |
| 26 | codex gpt-6-luna medium | 18 | 0.025 | 0.509 | not published | 40 |
| 27 | codex gpt-6-luna low | 10 | 0.000 | 0.469 | not published | 9 |
| 28 | claude claude-haiku-4-5 | 7 | 0.000 | 0.422 | not published | 541 |
| 29 | gemini gemini-4-argon-high | 50 | 0.571 | 0.618 | not published | 7620 |
| 30 | gemini gemini-3.8-flash-medium | 30 | 0.197 | 0.551 | not published | 4547 |
| 31 | grok grok-4.7 high | 35 | 0.247 | 0.578 | not published | 4722 |
| 32 | grok grok-4.7 low | 31 | 0.162 | 0.549 | not published | 2169 |

**bulk-mechanical**

| # | candidate | score | Terminal-Bench 4.0 | minutes / task | index run cost ($) |
|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 46 | 0.480 | 3.8 | 389 |
| 2 | claude claude-opus-5-5 medium | 48 | 0.525 | 7.1 | 2031 |
| 3 | codex gpt-6.1-terra high | 42 | 0.419 | 4.0 | 267 |
| 4 | claude claude-sonnet-5-5 high | 42 | 0.439 | 7.1 | 1268 |
| 5 | codex gpt-6.1-terra medium | 38 | 0.323 | 2.6 | 190 |
| 6 | codex gpt-6.1-sol low | 35 | 0.308 | 1.8 | 238 |
| 7 | claude claude-sonnet-5-5 medium | 31 | 0.298 | 3.7 | 679 |
| 8 | claude claude-haiku-5-5 low | 19 | 0.126 | 2.1 | 40 |
| 9 | codex gpt-6.1-terra low | 29 | 0.152 | 1.1 | 111 |
| 10 | codex gpt-6-luna low | 10 | 0.000 | 0.6 | 9 |
| 11 | claude claude-haiku-4-5 | 7 | 0.000 | 3.9 | 541 |
| 12 | gemini gemini-4-argon-high | 50 | 0.571 | 29.1 | 7620 |
| 13 | gemini gemini-3.8-flash-medium | 30 | 0.197 | 12.2 | 4547 |
| 14 | grok grok-4.7 low | 31 | 0.162 | 10.8 | 2169 |

**triage**

| # | candidate | score | index | index run cost ($) | minutes / task |
|---|---|---|---|---|---|
| 1 | codex gpt-6-luna high | 21 | 21.4 | 63 | 5.6 |
| 2 | gemini gemini-4-argon-high | 50 | 50.4 | 7620 | 29.1 |
| 3 | gemini gemini-3.8-flash-low | 23 | 22.5 | not published | not published |
| 4 | claude claude-haiku-5-5 medium | 25 | 24.6 | 73 | 4.1 |
| 5 | claude claude-haiku-5-5 low | 19 | 18.6 | 40 | 2.1 |
| 6 | claude claude-haiku-4-5 | 7 | 7.4 | 541 | 3.9 |

**hard-judgment**

| # | candidate | score | HLE | Briefcase analytical Elo | CritPt | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|---|
| 1 | claude claude-fable-5-2 xhigh | 62 | 0.689 | 1927 | 0.357 | not published | 11742 |
| 2 | claude claude-fable-5-2 medium | 56 | 0.619 | 1786 | 0.309 | not published | 3360 |
| 3 | claude claude-fable-5-2 low | 54 | 0.597 | 1731 | 0.294 | not published | 2862 |
| 4 | claude claude-fable-5-1 xhigh | 50 | 0.587 | 1914 | 0.311 | not published | 10097 |
| 5 | codex gpt-6.1-sol xhigh | 52 | 0.526 | 1691 | 0.317 | not published | 718 |
| 6 | gemini gemini-4-argon-high | 50 | 0.571 | 1553 | 0.271 | not published | 7620 |
| 7 | claude claude-opus-5-5 medium | 48 | 0.547 | 1858 | 0.277 | not published | 2031 |
| 8 | claude claude-fable-5-1 high | 47 | 0.559 | 1825 | 0.303 | not published | 6618 |
| 9 | claude claude-fable-5-1 medium | 43 | 0.538 | 1761 | 0.291 | not published | 4897 |
| 10 | codex gpt-6.1-sol medium | 46 | 0.499 | 1536 | 0.277 | not published | 389 |
| 11 | codex gpt-6-astra low | 43 | 0.492 | 1398 | 0.263 | not published | 1651 |
| 12 | claude claude-fable-5-1 low | 39 | 0.489 | 1700 | 0.277 | not published | 3886 |
| 13 | claude claude-opus-5-5 low | 35 | 0.483 | 1433 | 0.177 | not published | 980 |
| 14 | codex gpt-6.1-sol low | 35 | 0.474 | 1240 | 0.249 | not published | 238 |
| 15 | gemini gemini-3.8-flash-high | 31 | 0.478 | 1136 | 0.183 | not published | 5764 |
| 16 | claude claude-sonnet-5-5 medium | 31 | 0.398 | 1643 | 0.169 | not published | 679 |
| 17 | gemini gemini-3.8-flash-medium | 30 | 0.421 | 1106 | 0.123 | not published | 4547 |
| 18 | claude claude-haiku-5-5 high | 30 | 0.373 | 1688 | 0.186 | not published | 121 |
| 19 | claude claude-sonnet-5-5 low | 26 | 0.362 | 1434 | 0.114 | not published | 499 |
| 20 | codex gpt-6-luna high | 21 | 0.329 | 1176 | 0.154 | not published | 63 |
| 21 | codex gpt-6-luna medium | 18 | 0.283 | 1060 | 0.106 | not published | 40 |
| 22 | codex gpt-6-luna low | 10 | 0.203 | 653 | 0.026 | not published | 9 |
| 23 | claude claude-haiku-5-5 medium | 25 | 0.338 | 1586 | 0.129 | not published | 73 |
| 24 | claude claude-haiku-5-5 low | 19 | 0.270 | 1225 | 0.091 | not published | 40 |
| 25 | claude claude-haiku-4-5 | 7 | 0.104 | 448 | 0.000 | not published | 541 |
| 26 | grok grok-4.7 high | 35 | 0.423 | 1914 | 0.180 | not published | 4722 |
| 27 | grok grok-4.7 low | 31 | 0.392 | 1720 | 0.134 | not published | 2169 |

**taste-final**

| # | candidate | score | Briefcase overall Elo | Briefcase presentation Elo | GDPval | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | claude claude-sonnet-5-5 xhigh | 50 | 1742 | 1650 | not published | 2902 |
| 2 | codex gpt-6-astra xhigh | 55 | 1544 | 1524 | not published | 3746 |
| 3 | codex gpt-6.1-sol xhigh | 52 | 1503 | 1435 | not published | 718 |
| 4 | codex gpt-6.1-sol high | 50 | 1469 | 1388 | not published | 573 |
| 5 | claude claude-sonnet-5-5 high | 42 | 1634 | 1491 | not published | 1268 |
| 6 | codex gpt-6.1-sol medium | 46 | 1360 | 1265 | not published | 389 |
| 7 | codex gpt-6.1-terra xhigh | 45 | 1333 | 1374 | not published | 400 |
| 8 | grok grok-4.7 high | 35 | 1629 | 1512 | not published | 4722 |
| 9 | claude claude-haiku-5-5 xhigh | 35 | 1523 | 1391 | not published | 193 |
| 10 | grok grok-4.7 low | 31 | 1493 | 1400 | not published | 2169 |
| 11 | claude claude-haiku-5-5 high | 30 | 1441 | 1308 | not published | 121 |
| 12 | claude claude-haiku-5-5 medium | 25 | 1367 | 1224 | not published | 73 |
| 13 | codex gpt-6-luna xhigh | 23 | 1235 | 1332 | not published | 86 |
| 14 | codex gpt-6-luna high | 21 | 1187 | 1298 | not published | 63 |
| 15 | codex gpt-6-luna medium | 18 | 1096 | 1191 | not published | 40 |
| 16 | codex gpt-6-luna low | 10 | 740 | 776 | not published | 9 |
| 17 | claude claude-haiku-5-5 low | 19 | 1114 | 994 | not published | 40 |
| 18 | claude claude-haiku-4-5 | 7 | 616 | 674 | not published | 541 |
| 19 | gemini gemini-4-argon-high | 50 | 1485 | 1307 | not published | 7620 |
| 20 | gemini gemini-3.8-flash-medium | 30 | 1183 | 1197 | not published | 4547 |

**consult**

| # | candidate | score | index | index run cost ($) |
|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 55 | 55.3 | 3746 |
| 2 | claude claude-opus-5-5 xhigh | 57 | 57.4 | 4766 |
| 3 | grok grok-4.7 high | 35 | 35.2 | 4722 |
| 4 | gemini gemini-4-argon-high | 50 | 50.4 | 7620 |
| 5 | gemini gemini-3.8-flash-high | 31 | 30.8 | 5764 |

**ui-draft**

| # | candidate | score | MMMU-Pro | Terminal-Bench 4.0 | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 high | 52 | 0.858 | 0.566 | 2716 |
| 2 | codex gpt-6.1-sol xhigh | 52 | 0.851 | 0.540 | 718 |
| 3 | codex gpt-6.1-sol medium | 46 | 0.839 | 0.480 | 389 |
| 4 | claude claude-opus-5-5 medium | 48 | 0.857 | 0.525 | 2031 |
| 5 | codex gpt-6.1-terra high | 42 | 0.838 | 0.419 | 267 |
| 6 | claude claude-opus-5-5 low | 35 | 0.847 | 0.313 | 980 |
| 7 | codex gpt-6.1-terra medium | 38 | 0.828 | 0.323 | 190 |
| 8 | codex gpt-6.1-sol low | 35 | 0.831 | 0.308 | 238 |
| 9 | gemini gemini-4-argon-high | 50 | not published | 0.571 | 7620 |
| 10 | gemini gemini-3.8-flash-high | 31 | 0.856 | 0.197 | 5764 |
| 11 | codex gpt-6.1-terra low | 29 | 0.825 | 0.152 | 111 |
| 12 | codex gpt-6-luna xhigh | 23 | 0.797 | 0.081 | 86 |
| 13 | codex gpt-6-luna low | 10 | 0.760 | 0.000 | 9 |
| 14 | claude claude-haiku-4-5 | 7 | 0.586 | 0.000 | 541 |
| 15 | gemini gemini-3.8-flash-medium | 30 | 0.842 | 0.197 | 4547 |
| 16 | grok grok-4.7 low | 31 | 0.782 | 0.162 | 2169 |

**long-context**

| # | candidate | score | mlcrOverall | AA-LCR | index run cost ($) |
|---|---|---|---|---|---|
| 1 | codex gpt-6-astra medium | 52 | 0.383 | 0.797 | 2638 |
| 2 | codex gpt-6.1-sol medium | 46 | 0.322 | 0.833 | 389 |
| 3 | codex gpt-6-astra low | 43 | 0.339 | 0.800 | 1651 |
| 4 | codex gpt-6.1-sol low | 35 | 0.267 | 0.840 | 238 |
| 5 | codex gpt-6-luna low | 10 | 0.189 | 0.740 | 9 |
| 6 | claude claude-opus-5-5 xhigh | 57 | 0.250 | 0.847 | 4766 |
| 7 | claude claude-opus-5-5 medium | 48 | 0.222 | 0.843 | 2031 |
| 8 | claude claude-sonnet-5-5 low | 26 | 0.194 | 0.760 | 499 |
| 9 | claude claude-haiku-5-5 medium | 25 | 0.161 | 0.773 | 73 |
| 10 | claude claude-haiku-5-5 low | 19 | 0.122 | 0.720 | 40 |
| 11 | claude claude-haiku-4-5 | 7 | 0.050 | 0.743 | 541 |
| 12 | gemini gemini-4-argon-high | 50 | 0.139 | 0.797 | 7620 |
| 13 | gemini gemini-3.8-flash-medium | 30 | 0.128 | 0.840 | 4547 |
| 14 | grok grok-4.7 low | 31 | 0.211 | 0.800 | 2169 |

**fast-agentic**

| # | candidate | score | AutomationBench | minutes / task | first answer token (s) | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 46 | 0.626 | 3.8 | not published | 389 |
| 2 | codex gpt-6.1-terra medium | 38 | 0.578 | 2.6 | not published | 190 |
| 3 | codex gpt-6.1-terra low | 29 | 0.562 | 1.1 | not published | 111 |
| 4 | codex gpt-6-astra medium | 52 | 0.646 | 6.9 | not published | 2638 |
| 5 | codex gpt-6.1-sol low | 35 | 0.526 | 1.8 | not published | 238 |
| 6 | codex gpt-6-astra low | 43 | 0.591 | 3.8 | not published | 1651 |
| 7 | gemini gemini-4-argon-high | 50 | 0.775 | 29.1 | not published | 7620 |
| 8 | gemini gemini-3.8-flash-medium | 30 | 0.609 | 12.2 | not published | 4547 |
| 9 | claude claude-sonnet-5-5 medium | 31 | 0.549 | 3.7 | not published | 679 |
| 10 | claude claude-opus-5-5 low | 35 | 0.529 | 3.0 | not published | 980 |

**live-search**

| # | candidate | score | knowledge (omniscience) | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 35 | 30.0 | not published | 4722 |
| 2 | gemini gemini-4-argon-high | 50 | 46.1 | not published | 7620 |
| 3 | gemini gemini-3.8-flash-high | 31 | 23.3 | not published | 5764 |
| 4 | claude claude-opus-5-5 low | 35 | 39.0 | not published | 980 |

**coding-overflow**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 35 | 0.247 | 0.578 | 4722 |
| 2 | gemini gemini-4-argon-high | 50 | 0.571 | 0.618 | 7620 |
| 3 | gemini gemini-3.8-flash-high | 31 | 0.197 | 0.566 | 5764 |
| 4 | kimi kimi-code/k3 | not scored | — | — | — |
| 5 | qwen qwen3.8-max | not scored | — | — | — |
| 6 | opencode - | not scored | — | — | — |

## Previous approved snapshot — 2026-10-27 (GPT-6.1 Terra added; approved 2026-10-27)

OpenAI released GPT-6.1 Terra on 2026-10-26 (API model ID `gpt-6.1-terra`;
`reasoning.effort` none, low, medium (default), high, xhigh and max; $1 / $5 per
million input / output tokens) in ChatGPT, Codex and the API. AA v4.3.2 scores six
rows, none estimated: max 48.11 / 48, xhigh 45.36 / 45, high 43.87 / 44,
medium 41.32 / 41, low 36.21 / 36 and non-reasoning 33.49 / 33. They are added as
`codex/gpt-6-1-terra*`, each copying its GPT-5.6 Terra sibling's shape, so the
policy grows from 124 to 130 scored rows (Codex 57 -> 63). Every existing score,
raw score and the ordering are unchanged. Evidence:
`docs/reports/aa-gpt-6-1-terra-evidence-2026-10-27.md` and
`docs/reports/aa-rebaseline-2026-10-27.md`.

The extract is a single capture of the Gemini 4 Argon page (715 records, every
policy slug present), as on 2026-10-14; the Terra page itself embeds only 17
records, too few to rebuild the policy. Its Terra rows equal the six Terra
pages' values field for field; only the max row's display name differs.

`aa_rebaseline.py value` puts Terra in four lanes. Each Terra row is inserted at
the position the value rule gives it; every other rung and every first choice is
unchanged:

- `hardest-coding`: xhigh, high and medium right after GPT-6.1 Sol medium.
- `bulk-mechanical`: high and medium right after GPT-6.1 Sol high.
- `ui-draft`: high right after GPT-6.1 Sol high; low right after GPT-6 Astra low.
- `fast-agentic`: medium and low right after GPT-6.1 Sol medium.

Terra is in no pick of `hard-judgment`, `taste-final` or `long-context`.
`triage`, `consult`, `live-search` and `coding-overflow` are not value lanes and
do not change. Max stays explicit-only, and the non-reasoning row is in no lane.

Not acted on: the 2026-10-27 capture re-measures several fields for existing rows
(mlcrOverall on 116 slugs, for example Claude Opus 5 high 0.594 -> 0.117). With the
2026-10-18 policy and this capture, the `long-context` value picks would become
GPT-6 Astra medium, GPT-6.1 Sol medium and GPT-6 Sol rows instead of Claude
Opus 5. That is a separate routing decision, so `long-context` keeps its
2026-10-14 chain until the operator decides. No other lane's picks change
without Terra.

Transport: `build_overlay.py` lists the five reasoning rows and the non-reasoning
row as probe candidates (`cx-gpt-6_1-terra-*`); the snapshot is registered in
`config/transport-compatibility.json`. The local Codex CLI 0.164.0 model cache
lists `gpt-6.1-terra` with low through ultra and no `none`, so the non-reasoning
probe may stay unproven. Every host needs `omnilane resign` after merge.

### Computed value picks

Generated by `python3 scripts/aa_rebaseline.py value --extract docs/reports/aa-v4.3.2-extract-2026-10-27.json`.

**hardest-coding** — Terminal-Bench 4.0, band 0.02; SciCode within 0.05; near-ties only

- codex gpt-6-astra xhigh (score 52)
- codex gpt-6.1-sol xhigh (score 51)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol medium (score 48)
- codex gpt-6.1-terra xhigh (score 45)
- codex gpt-6.1-terra high (score 44)
- codex gpt-6.1-terra medium (score 41)
- claude claude-opus-5 low (score 39)

**bulk-mechanical** — Terminal-Bench 4.0, band 0.06; minutes / task within 2.0; wide band

- codex gpt-6.1-sol medium (score 48)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-terra high (score 44)
- codex gpt-6.1-terra medium (score 41)
- claude claude-haiku-5-5 medium (score 34)
- claude claude-haiku-5-5 low (score 29)
- ceiling 51: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-sol-high
- ceiling 50: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-high
- ceiling 38: the chain gives claude/claude-haiku-5-5-medium, the rule prefers claude/claude-haiku-5-5-low

**hard-judgment** — HLE, band 0.02; Briefcase analytical Elo within 150; near-ties only

- claude claude-opus-5-5 xhigh (score 56)
- claude claude-fable-5-1 xhigh (score 53)
- claude claude-opus-5-5 medium (score 51)
- claude claude-fable-5-1 medium (score 49)
- claude claude-opus-5 high (score 48)
- claude claude-opus-5 medium (score 45)
- claude claude-opus-5-5 low (score 42)
- gemini gemini-3.8-flash high (score 41)
- codex gpt-5.6-sol medium (score 39)

**taste-final** — Briefcase overall Elo, band 30; Briefcase presentation Elo within 100; near-ties only

- claude claude-sonnet-5-5 xhigh (score 52)
- claude claude-sonnet-5-5 high (score 47)
- grok grok-4.7 high (score 46)
- grok grok-4.6 high (score 44)
- claude claude-haiku-5-5 xhigh (score 41)
- claude claude-haiku-5-5 high (score 38)

**ui-draft** — MMMU-Pro, band 0.01; Terminal-Bench 4.0 within 0.05; wide band

- claude claude-opus-5-5 high (score 54)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-terra high (score 44)
- claude claude-opus-5-5 low (score 42)
- gemini gemini-3.8-flash high (score 41)
- codex gpt-6.1-terra low (score 36)
- ceiling 55: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 54: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 50: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-terra-high

**fast-agentic** — AutomationBench, band 0.03; minutes / task within 1.0; wide band

- codex gpt-6.1-sol medium (score 48)
- codex gpt-6.1-terra medium (score 41)
- codex gpt-6.1-terra low (score 36)
- ceiling 49: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-medium
- ceiling 48: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-terra-medium
- ceiling 47: the chain gives codex/gpt-6-1-terra-medium, the rule prefers codex/gpt-6-1-terra-low
- ceiling 46: the chain gives codex/gpt-6-1-terra-medium, the rule prefers codex/gpt-6-1-terra-low
- ceiling 45: the chain gives codex/gpt-6-1-terra-medium, the rule prefers codex/gpt-6-1-terra-low
- ceiling 44: the chain gives codex/gpt-6-1-terra-medium, the rule prefers codex/gpt-6-1-terra-low
- ceiling 43: the chain gives codex/gpt-6-1-terra-medium, the rule prefers codex/gpt-6-1-terra-low
- ceiling 42: the chain gives codex/gpt-6-1-terra-medium, the rule prefers codex/gpt-6-1-terra-low
- ceiling 41: the chain gives codex/gpt-6-1-terra-medium, the rule prefers codex/gpt-6-1-terra-low

**long-context** — mlcrOverall, band 0.02; near-ties only

- codex gpt-6-astra medium (score 50)
- codex gpt-6.1-sol medium (score 48)
- codex gpt-6-sol xhigh (score 44)
- codex gpt-6-sol medium (score 40)
- codex gpt-6-sol low (score 34)
- codex gpt-5.6-terra medium (score 30)

### Current lane measurements

Generated by `python3 scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v4.3.2-extract-2026-10-27.json`.
The historical sections below retain their original captures.

**hardest-coding**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 0.596 | 0.557 | not published | 3803 |
| 2 | gemini gemini-4-argon-high | 53 | 0.571 | 0.618 | not published | 2101 |
| 3 | codex gpt-6.1-sol xhigh | 51 | 0.540 | 0.557 | not published | 662 |
| 4 | claude claude-opus-5-5 medium | 51 | 0.525 | 0.593 | not published | 1627 |
| 5 | codex gpt-6.1-sol high | 50 | 0.515 | 0.558 | not published | 521 |
| 6 | codex gpt-6-astra medium | 50 | 0.495 | 0.542 | not published | 2434 |
| 7 | codex gpt-6.1-sol medium | 48 | 0.480 | 0.532 | not published | 361 |
| 8 | codex gpt-6.1-terra xhigh | 45 | 0.465 | 0.534 | not published | 365 |
| 9 | codex gpt-6.1-terra high | 44 | 0.419 | 0.516 | not published | 239 |
| 10 | codex gpt-6.1-terra medium | 41 | 0.323 | 0.516 | not published | 175 |
| 11 | claude claude-fable-5-1 medium | 49 | 0.449 | 0.564 | not published | 3983 |
| 12 | claude claude-opus-5 high | 48 | 0.460 | 0.554 | not published | 4332 |
| 13 | claude claude-sonnet-5-5 high | 47 | 0.439 | 0.537 | not published | 1027 |
| 14 | codex gpt-6-astra low | 46 | 0.419 | 0.541 | not published | 1537 |
| 15 | claude claude-opus-5 medium | 45 | 0.343 | 0.515 | not published | 2732 |
| 16 | claude claude-opus-5-5 low | 42 | 0.313 | 0.586 | not published | 860 |
| 17 | claude claude-haiku-5-5 xhigh | 41 | 0.293 | 0.517 | not published | 158 |
| 18 | claude claude-sonnet-5-5 medium | 41 | 0.298 | 0.529 | not published | 622 |
| 19 | claude claude-opus-5 low | 39 | 0.263 | 0.492 | not published | 1561 |
| 20 | grok grok-4.7 high | 46 | 0.247 | 0.578 | not published | 3473 |
| 21 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 | not published | 3770 |

**bulk-mechanical**

| # | candidate | score | Terminal-Bench 4.0 | minutes / task | index run cost ($) |
|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 48 | 0.480 | 2.5 | 361 |
| 2 | claude claude-opus-5-5 medium | 51 | 0.525 | 3.3 | 1627 |
| 3 | codex gpt-6-astra medium | 50 | 0.495 | 2.8 | 2434 |
| 4 | codex gpt-6.1-sol high | 50 | 0.515 | 3.8 | 521 |
| 5 | codex gpt-6.1-terra high | 44 | 0.419 | 1.6 | 239 |
| 6 | codex gpt-6.1-terra medium | 41 | 0.323 | 1.1 | 175 |
| 7 | claude claude-sonnet-5-5 high | 47 | 0.439 | 3.6 | 1027 |
| 8 | codex gpt-6.1-sol low | 42 | 0.308 | 1.3 | 250 |
| 9 | codex gpt-6-astra low | 46 | 0.419 | 1.5 | 1537 |
| 10 | codex gpt-6-sol high | 42 | 0.263 | 1.5 | 605 |
| 11 | codex gpt-5.6-sol high | 42 | 0.207 | 2.7 | 1487 |
| 12 | claude claude-opus-5-5 low | 42 | 0.313 | 1.3 | 860 |
| 13 | claude claude-haiku-5-5 xhigh | 41 | 0.293 | 4.8 | 158 |
| 14 | claude claude-sonnet-5-5 medium | 41 | 0.298 | 2.0 | 622 |
| 15 | claude claude-haiku-5-5 high | 38 | 0.217 | 3.2 | 94 |
| 16 | claude claude-haiku-5-5 medium | 34 | 0.152 | 2.0 | 56 |
| 17 | claude claude-haiku-5-5 low | 29 | 0.126 | 1.0 | 34 |
| 18 | codex gpt-6-sol medium | 40 | 0.187 | not published | 416 |
| 19 | claude claude-opus-5 low | 39 | 0.263 | 2.9 | 1561 |
| 20 | codex gpt-6-sol low | 34 | 0.091 | 0.5 | 269 |
| 21 | gemini gemini-4-argon-high | 53 | 0.571 | 12.1 | 2101 |
| 22 | gemini gemini-3.8-flash-high | 41 | 0.197 | 9.0 | 3770 |

**triage**

| # | candidate | score | index | index run cost ($) | minutes / task |
|---|---|---|---|---|---|
| 1 | codex gpt-6-luna high | 33 | 32.9 | 48 | 2.7 |
| 2 | codex gpt-5.6-luna high | 32 | 32.1 | 108 | 1.9 |
| 3 | gemini gemini-4-argon-high | 53 | 52.6 | 2101 | 12.1 |
| 4 | gemini gemini-3.8-flash-low | 33 | 33.5 | not published | not published |
| 5 | claude claude-haiku-5-5 medium | 34 | 34.5 | 56 | 2.0 |
| 6 | claude claude-haiku-5-5 low | 29 | 29.5 | 34 | 1.0 |
| 7 | claude claude-sonnet-5 low | 24 | 24.3 | 653 | 2.3 |
| 8 | claude claude-haiku-4-5 | 17 | 16.9 | 547 | 2.4 |

**hard-judgment**

| # | candidate | score | HLE | Briefcase analytical Elo | CritPt | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 xhigh | 56 | 0.575 | 2081 | 0.317 | not published | 4057 |
| 2 | claude claude-fable-5-1 xhigh | 53 | 0.587 | 1915 | 0.311 | not published | 9063 |
| 3 | gemini gemini-4-argon-high | 53 | 0.571 | 1551 | 0.271 | not published | 2101 |
| 4 | claude claude-opus-5-5 medium | 51 | 0.547 | 1860 | 0.277 | not published | 1627 |
| 5 | claude claude-fable-5-1 medium | 49 | 0.538 | 1761 | 0.291 | not published | 3983 |
| 6 | claude claude-opus-5 high | 48 | 0.528 | 1805 | 0.283 | not published | 4332 |
| 7 | claude claude-opus-5 medium | 45 | 0.513 | 1630 | 0.269 | not published | 2732 |
| 8 | claude claude-opus-5-5 low | 42 | 0.483 | 1434 | 0.177 | not published | 860 |
| 9 | codex gpt-6.1-sol xhigh | 51 | 0.526 | 1691 | 0.317 | not published | 662 |
| 10 | codex gpt-6-astra high | 51 | 0.531 | 1672 | 0.289 | not published | 2925 |
| 11 | grok grok-4.7 high | 46 | 0.423 | 1916 | 0.180 | not published | 3473 |
| 12 | gemini gemini-3.8-flash-high | 41 | 0.478 | 1137 | 0.183 | not published | 3770 |

**taste-final**

| # | candidate | score | Briefcase overall Elo | Briefcase presentation Elo | GDPval | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | claude claude-sonnet-5-5 xhigh | 52 | 1743 | 1647 | not published | 2177 |
| 2 | claude claude-opus-5-5 xhigh | 56 | 1760 | 1642 | not published | 4057 |
| 3 | claude claude-opus-5-5 high | 54 | 1681 | 1550 | not published | 2172 |
| 4 | claude claude-sonnet-5-5 high | 47 | 1634 | 1493 | not published | 1027 |
| 5 | claude claude-opus-5-5 medium | 51 | 1621 | 1505 | not published | 1627 |
| 6 | grok grok-4.7 high | 46 | 1629 | 1509 | not published | 3473 |
| 7 | codex gpt-6-astra xhigh | 52 | 1543 | 1519 | not published | 3803 |
| 8 | claude claude-haiku-5-5 xhigh | 41 | 1524 | 1391 | not published | 158 |
| 9 | gemini gemini-4-argon-high | 53 | 1483 | 1305 | not published | 2101 |
| 10 | claude claude-haiku-5-5 high | 38 | 1440 | 1307 | not published | 94 |
| 11 | gemini gemini-3.8-flash-high | 41 | 1202 | 1225 | not published | 3770 |

**consult**

| # | candidate | score | index | index run cost ($) |
|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 52.4 | 3803 |
| 2 | claude claude-opus-5-5 xhigh | 56 | 56.0 | 4057 |
| 3 | grok grok-4.7 high | 46 | 46.3 | 3473 |
| 4 | gemini gemini-4-argon-high | 53 | 52.6 | 2101 |
| 5 | gemini gemini-3.8-flash-high | 41 | 40.9 | 3770 |

**ui-draft**

| # | candidate | score | MMMU-Pro | Terminal-Bench 4.0 | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 high | 54 | 0.858 | 0.566 | 2172 |
| 2 | codex gpt-6.1-sol high | 50 | 0.849 | 0.515 | 521 |
| 3 | codex gpt-6.1-terra high | 44 | 0.838 | 0.419 | 239 |
| 4 | claude claude-opus-5-5 medium | 51 | 0.857 | 0.525 | 1627 |
| 5 | codex gpt-6-astra medium | 50 | 0.851 | 0.495 | 2434 |
| 6 | codex gpt-6.1-sol medium | 48 | 0.839 | 0.480 | 361 |
| 7 | codex gpt-6.1-sol low | 42 | 0.831 | 0.308 | 250 |
| 8 | claude claude-opus-5-5 low | 42 | 0.847 | 0.313 | 860 |
| 9 | codex gpt-6-astra low | 46 | 0.846 | 0.419 | 1537 |
| 10 | codex gpt-6.1-terra low | 36 | 0.825 | 0.152 | 115 |
| 11 | codex gpt-6-sol medium | 40 | 0.804 | 0.187 | 416 |
| 12 | gemini gemini-4-argon-high | 53 | not published | 0.571 | 2101 |
| 13 | gemini gemini-3.8-flash-high | 41 | 0.856 | 0.197 | 3770 |

**long-context**

| # | candidate | score | mlcrOverall | AA-LCR | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5 high | 48 | 0.117 | 0.790 | 4332 |
| 2 | claude claude-opus-5 medium | 45 | 0.139 | 0.820 | 2732 |
| 3 | claude claude-opus-5 low | 39 | 0.139 | 0.813 | 1561 |
| 4 | codex gpt-5.6-terra xhigh | 38 | 0.228 | 0.790 | 1187 |
| 5 | gemini gemini-4-argon-high | 53 | 0.139 | 0.797 | 2101 |
| 6 | gemini gemini-3.8-flash-high | 41 | 0.106 | 0.813 | 3770 |

**fast-agentic**

| # | candidate | score | AutomationBench | minutes / task | first answer token (s) | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 48 | 0.626 | 2.5 | 4 | 361 |
| 2 | codex gpt-6.1-terra medium | 41 | 0.578 | 1.1 | 1 | 175 |
| 3 | codex gpt-6.1-terra low | 36 | 0.562 | 0.5 | 1 | 115 |
| 4 | codex gpt-6-astra medium | 50 | 0.646 | 2.8 | 6 | 2434 |
| 5 | codex gpt-6.1-sol low | 42 | 0.526 | 1.3 | 3 | 250 |
| 6 | codex gpt-6-sol low | 34 | 0.539 | 0.5 | 2 | 269 |
| 7 | codex gpt-6-astra low | 46 | 0.591 | 1.5 | 3 | 1537 |
| 8 | gemini gemini-4-argon-high | 53 | 0.775 | 12.1 | 52 | 2101 |
| 9 | gemini gemini-3.8-flash-medium | 40 | 0.609 | not published | not published | 2703 |
| 10 | claude claude-sonnet-5-5 medium | 41 | 0.549 | 2.0 | 3 | 622 |
| 11 | claude claude-opus-5-5 low | 42 | 0.529 | 1.3 | 10 | 860 |

**live-search**

| # | candidate | score | knowledge (omniscience) | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 30.9 | not published | 3473 |
| 2 | gemini gemini-4-argon-high | 53 | 42.4 | not published | 2101 |
| 3 | gemini gemini-3.8-flash-high | 41 | 29.6 | not published | 3770 |
| 4 | claude claude-opus-5-5 low | 42 | 38.9 | not published | 860 |

**coding-overflow**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 0.247 | 0.578 | 3473 |
| 2 | gemini gemini-4-argon-high | 53 | 0.571 | 0.618 | 2101 |
| 3 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 | 3770 |
| 4 | kimi kimi-code/k3 | not scored | — | — | — |
| 5 | qwen qwen3.8-max | not scored | — | — | — |
| 6 | opencode - | not scored | — | — | — |

## Previous approved snapshot — 2026-10-18 (approved 2026-10-19; no new routing decision)

Snapshot `aa-v4.3.2-2026-10-18-v1` is built from the same 2026-10-14 extract and
reverses the 2026-10-02 retirement of the three `gpt-5.4-mini` rows. The score
table follows what the vendor offers, not whether one ChatGPT account can call
the model. `codex/gpt-5-4-mini` 24.07 / 24, `codex/gpt-5-4-mini-medium` 19.75 / 20
(estimated) and `codex/gpt-5-4-mini-non-reasoning` 11.14 / 11 (estimated) return
to the scored table, which grows from 121 to 124 rows (Codex 54 -> 57); unknown
rows go from 12 to 9. Every other score and the ordering are unchanged.
`routing.yaml` does not change, and `aa_rebaseline.py lanes` lists none of the
three in any lane. The configure alias and the probe candidates return, so a
host whose account can call the model can prove its transport with
`omnilane resign`. Evidence: `docs/reports/aa-gpt-5-4-mini-evidence-2026-10-18.md`
and `docs/reports/aa-rebaseline-2026-10-18.md`.

## Previous approved snapshot — 2026-10-14

The supplied AA extract adds Gemini 4 Argon (High) to policy coverage: measured
index 52.5605655745982, stored raw score 52.56, rounded score 53, not estimated.
The policy now contains 121 scored configurations. Haiku 4.5 changes from
16.88 / 17 to 15.41 / 15; GPT-oss 20B changes from 9.95 / 10 to 8.97 / 9.
Haiku 5.5 low has a sub-centesimal source change; its stored 29.45 / 29 is unchanged.

The value tool selects only per-ceiling winners, so it does not supply a
position for Argon. The operator-approved 2026-10-14 access snapshot adds its High row to all
eleven lanes containing Gemini 3.8 Flash. The third-round correction preserves
the original value and purpose defaults: `bulk-mechanical` and `fast-agentic`
start with GPT-6.1 Sol medium for throughput value; `triage` starts with
GPT-6 Luna high for low-cost filtering; `live-search` and `coding-overflow`
start with Grok 4.7 high for realtime X/web search and Codex-quota relief.
In these five lanes, Argon occupies the Gemini family slot immediately before
the first Gemini 3.8 Flash row, providing access on Antigravity-only hosts.
Removing Argon and retired Grok 4.6 reproduces the remaining original `1072603` chains in order.
This addition does not claim Argon is the cheapest near-tie winner.

The other six lanes retain their second-round placements. `hardest-coding`,
`hard-judgment` and `taste-final` use the lane's published measurement, with
lower index run cost breaking equal measurements. `consult` preserves vendor
blocks and `--vendor` semantics, putting Argon first only within Gemini.
Argon's MMMU-Pro and mlcrOverall are unpublished; `ui-draft` and `long-context`
place it immediately before Flash for access without claiming a measured win.
Argon provides generic web search when selected as a `live-search` fallback;
Grok remains first for native X context. Argon's first-token latency is also
unpublished, so its `fast-agentic` fallback position does not claim low latency.
Caller ceilings and per-host transport proof continue to apply.

The agy selector is `gemini-4-argon-high`, advertised for Google AI Ultra in
[Google's 2026-10-13 announcement](https://antigravity.google/blog/gemini-4-argon-in-google-antigravity/)
and supplied as verified binary-catalog evidence by the task controller.
It is registered as a candidate in the policy, configurator and probe plan;
`runtime_verified` remains false until a host's actual probe passes. A newly
probed unavailable selector stays unproven without replacing working mappings
or blocking other vendors. This work did not run a host re-sign or provider call.

Medium and Low are recorded in `unknown_configs` following Gemini 3.6's
unscored-effort convention: score null, authority ineligible, no lane, no probe
candidate, and no borrowed High score. There are 121 scored and 12 unknown rows;
the configurator coverage inventory now has 114 entries. The operator approved this snapshot on 2026-10-18.
See [the third-round report](reports/REPORT-3.md) for positions and validation.

Native Grok 4.5/4.6 and agy Gemini 3.6/3.7 Flash were retired on 2026-10-18
following operator-reported catalog rejection. They are absent from native menus,
probe candidates and current lanes; historical scores and captures remain intact.
OpenRouter/OpenCode catalogs are independent and retain their API entries.

### Current lane measurements

Generated by `python3 scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v4.3.2-extract-2026-10-14.json`.
The historical sections below retain their original captures.


**hardest-coding**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 0.596 | 0.557 | not published | 3803 |
| 2 | gemini gemini-4-argon-high | 53 | 0.571 | 0.618 | not published | 2407 |
| 3 | codex gpt-6.1-sol xhigh | 51 | 0.540 | 0.557 | not published | 662 |
| 4 | claude claude-opus-5-5 medium | 51 | 0.525 | 0.593 | not published | 1627 |
| 5 | codex gpt-6.1-sol high | 50 | 0.515 | 0.558 | not published | 521 |
| 6 | codex gpt-6-astra medium | 50 | 0.495 | 0.542 | not published | 2434 |
| 7 | codex gpt-6.1-sol medium | 48 | 0.480 | 0.532 | not published | 361 |
| 8 | claude claude-fable-5-1 medium | 49 | 0.449 | 0.564 | not published | 3983 |
| 9 | claude claude-opus-5 high | 48 | 0.460 | 0.554 | not published | 4332 |
| 10 | claude claude-sonnet-5-5 high | 47 | 0.439 | 0.537 | not published | 1027 |
| 11 | codex gpt-6-astra low | 46 | 0.419 | 0.541 | not published | 1537 |
| 12 | claude claude-opus-5 medium | 45 | 0.343 | 0.515 | not published | 2732 |
| 13 | claude claude-opus-5-5 low | 42 | 0.313 | 0.586 | not published | 860 |
| 14 | claude claude-haiku-5-5 xhigh | 41 | 0.293 | 0.517 | not published | 158 |
| 15 | claude claude-sonnet-5-5 medium | 41 | 0.298 | 0.529 | not published | 622 |
| 16 | claude claude-opus-5 low | 39 | 0.263 | 0.492 | not published | 1561 |
| 17 | grok grok-4.7 high | 46 | 0.247 | 0.578 | not published | 3881 |
| 18 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 | not published | 1623 |

**bulk-mechanical**

| # | candidate | score | Terminal-Bench 4.0 | minutes / task | index run cost ($) |
|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 48 | 0.480 | 2.4 | 361 |
| 2 | claude claude-opus-5-5 medium | 51 | 0.525 | 3.4 | 1627 |
| 3 | codex gpt-6-astra medium | 50 | 0.495 | 3.0 | 2434 |
| 4 | codex gpt-6.1-sol high | 50 | 0.515 | 3.8 | 521 |
| 5 | claude claude-sonnet-5-5 high | 47 | 0.439 | 4.0 | 1027 |
| 6 | codex gpt-6.1-sol low | 42 | 0.308 | 1.3 | 250 |
| 7 | codex gpt-6-astra low | 46 | 0.419 | 1.4 | 1537 |
| 8 | codex gpt-6-sol high | 42 | 0.263 | 1.5 | 605 |
| 9 | codex gpt-5.6-sol high | 42 | 0.207 | 2.5 | 1487 |
| 10 | claude claude-opus-5-5 low | 42 | 0.313 | 1.3 | 860 |
| 11 | claude claude-haiku-5-5 xhigh | 41 | 0.293 | 4.8 | 158 |
| 12 | claude claude-sonnet-5-5 medium | 41 | 0.298 | 2.2 | 622 |
| 13 | claude claude-haiku-5-5 high | 38 | 0.217 | 3.2 | 94 |
| 14 | claude claude-haiku-5-5 medium | 34 | 0.152 | 2.0 | 56 |
| 15 | claude claude-haiku-5-5 low | 29 | 0.126 | 1.1 | 34 |
| 16 | codex gpt-6-sol medium | 40 | 0.187 | not published | 416 |
| 17 | claude claude-opus-5 low | 39 | 0.263 | 2.7 | 1561 |
| 18 | codex gpt-6-sol low | 34 | 0.091 | 0.6 | 269 |
| 19 | gemini gemini-4-argon-high | 53 | 0.571 | not published | 2407 |
| 20 | gemini gemini-3.8-flash-high | 41 | 0.197 | 7.8 | 1623 |

**triage**

| # | candidate | score | index | index run cost ($) | minutes / task |
|---|---|---|---|---|---|
| 1 | codex gpt-6-luna high | 33 | 32.9 | 48 | 2.5 |
| 2 | codex gpt-5.6-luna high | 32 | 32.1 | 108 | 2.0 |
| 3 | gemini gemini-4-argon-high | 53 | 52.6 | 2407 | not published |
| 4 | gemini gemini-3.8-flash-low | 33 | 33.5 | not published | not published |
| 5 | claude claude-haiku-5-5 medium | 34 | 34.5 | 56 | 2.0 |
| 6 | claude claude-haiku-5-5 low | 29 | 29.5 | 34 | 1.1 |
| 7 | claude claude-sonnet-5 low | 24 | 24.3 | 653 | 2.3 |
| 8 | claude claude-haiku-4-5 | 17 | 16.9 | 594 | 2.5 |

**hard-judgment**

| # | candidate | score | HLE | Briefcase analytical Elo | CritPt | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 xhigh | 56 | 0.575 | 2100 | 0.317 | not published | 4057 |
| 2 | claude claude-fable-5-1 xhigh | 53 | 0.587 | 1930 | 0.311 | not published | 9063 |
| 3 | gemini gemini-4-argon-high | 53 | 0.571 | 1565 | 0.271 | not published | 2407 |
| 4 | claude claude-opus-5-5 medium | 51 | 0.547 | 1878 | 0.277 | not published | 1627 |
| 5 | claude claude-fable-5-1 medium | 49 | 0.538 | 1772 | 0.291 | not published | 3983 |
| 6 | claude claude-opus-5 high | 48 | 0.528 | 1814 | 0.283 | not published | 4332 |
| 7 | claude claude-opus-5 medium | 45 | 0.513 | 1636 | 0.269 | not published | 2732 |
| 8 | claude claude-opus-5-5 low | 42 | 0.483 | 1440 | 0.177 | not published | 860 |
| 9 | codex gpt-6.1-sol xhigh | 51 | 0.526 | 1699 | 0.317 | not published | 662 |
| 10 | codex gpt-6-astra high | 51 | 0.531 | 1678 | 0.289 | not published | 2925 |
| 11 | grok grok-4.7 high | 46 | 0.423 | 1928 | 0.180 | not published | 3881 |
| 12 | gemini gemini-3.8-flash-high | 41 | 0.478 | 1140 | 0.183 | not published | 1623 |

**taste-final**

| # | candidate | score | Briefcase overall Elo | Briefcase presentation Elo | GDPval | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | claude claude-sonnet-5-5 xhigh | 52 | 1752 | 1646 | 0.615 | 2177 |
| 2 | claude claude-opus-5-5 xhigh | 56 | 1766 | 1642 | 0.668 | 4057 |
| 3 | claude claude-opus-5-5 high | 54 | 1688 | 1553 | 0.601 | 2172 |
| 4 | claude claude-sonnet-5-5 high | 47 | 1638 | 1493 | 0.525 | 1027 |
| 5 | claude claude-opus-5-5 medium | 51 | 1627 | 1503 | 0.542 | 1627 |
| 6 | grok grok-4.7 high | 46 | 1634 | 1507 | 0.604 | 3881 |
| 7 | codex gpt-6-astra xhigh | 52 | 1546 | 1518 | 0.527 | 3803 |
| 8 | claude claude-haiku-5-5 xhigh | 41 | 1533 | 1393 | 0.505 | 158 |
| 9 | gemini gemini-4-argon-high | 53 | 1488 | 1304 | 0.562 | 2407 |
| 10 | claude claude-haiku-5-5 high | 38 | 1442 | 1305 | 0.459 | 94 |
| 11 | gemini gemini-3.8-flash-high | 41 | 1203 | 1223 | 0.468 | 1623 |

**consult**

| # | candidate | score | index | index run cost ($) |
|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 52.4 | 3803 |
| 2 | claude claude-opus-5-5 xhigh | 56 | 56.0 | 4057 |
| 3 | grok grok-4.7 high | 46 | 46.3 | 3881 |
| 4 | gemini gemini-4-argon-high | 53 | 52.6 | 2407 |
| 5 | gemini gemini-3.8-flash-high | 41 | 40.9 | 1623 |

**ui-draft**

| # | candidate | score | MMMU-Pro | Terminal-Bench 4.0 | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 high | 54 | 0.858 | 0.566 | 2172 |
| 2 | codex gpt-6.1-sol high | 50 | 0.849 | 0.515 | 521 |
| 3 | claude claude-opus-5-5 medium | 51 | 0.857 | 0.525 | 1627 |
| 4 | codex gpt-6-astra medium | 50 | 0.851 | 0.495 | 2434 |
| 5 | codex gpt-6.1-sol medium | 48 | 0.839 | 0.480 | 361 |
| 6 | codex gpt-6.1-sol low | 42 | 0.831 | 0.308 | 250 |
| 7 | claude claude-opus-5-5 low | 42 | 0.847 | 0.313 | 860 |
| 8 | codex gpt-6-astra low | 46 | 0.846 | 0.419 | 1537 |
| 9 | codex gpt-6-sol medium | 40 | 0.804 | 0.187 | 416 |
| 10 | gemini gemini-4-argon-high | 53 | not published | 0.571 | 2407 |
| 11 | gemini gemini-3.8-flash-high | 41 | 0.856 | 0.197 | 1623 |

**long-context**

| # | candidate | score | mlcrOverall | AA-LCR | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5 high | 48 | 0.594 | 0.790 | 4332 |
| 2 | claude claude-opus-5 medium | 45 | 0.561 | 0.820 | 2732 |
| 3 | claude claude-opus-5 low | 39 | 0.539 | 0.813 | 1561 |
| 4 | codex gpt-5.6-terra xhigh | 38 | 0.217 | 0.790 | 1187 |
| 5 | gemini gemini-4-argon-high | 53 | not published | 0.797 | 2407 |
| 6 | gemini gemini-3.8-flash-high | 41 | 0.217 | 0.813 | 1623 |

**fast-agentic**

| # | candidate | score | AutomationBench | minutes / task | first answer token (s) | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 48 | 0.626 | 2.4 | 8 | 361 |
| 2 | codex gpt-6-astra medium | 50 | 0.646 | 3.0 | 7 | 2434 |
| 3 | codex gpt-6.1-sol low | 42 | 0.526 | 1.3 | 3 | 250 |
| 4 | codex gpt-6-sol low | 34 | 0.539 | 0.6 | 2 | 269 |
| 5 | codex gpt-6-astra low | 46 | 0.591 | 1.4 | 3 | 1537 |
| 6 | gemini gemini-4-argon-high | 53 | 0.775 | not published | not published | 2407 |
| 7 | gemini gemini-3.8-flash-medium | 40 | 0.609 | not published | not published | 1100 |
| 8 | claude claude-sonnet-5-5 medium | 41 | 0.549 | 2.2 | 1 | 622 |
| 9 | claude claude-opus-5-5 low | 42 | 0.529 | 1.3 | 12 | 860 |

**live-search**

| # | candidate | score | knowledge (omniscience) | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 30.9 | not published | 3881 |
| 2 | gemini gemini-4-argon-high | 53 | 42.4 | not published | 2407 |
| 3 | gemini gemini-3.8-flash-high | 41 | 29.6 | not published | 1623 |
| 4 | claude claude-opus-5-5 low | 42 | 38.9 | not published | 860 |

**coding-overflow**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 0.247 | 0.578 | 3881 |
| 2 | gemini gemini-4-argon-high | 53 | 0.571 | 0.618 | 2407 |
| 3 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 | 1623 |
| 4 | kimi kimi-code/k3 | not scored | — | — | — |
| 5 | qwen qwen3.8-max | not scored | — | — | — |
| 6 | opencode - | not scored | — | — | — |

## Previous approved snapshot — 2026-10-08

The 39-page merge contains 231 vendor records and covers all 120 approved scored rows.
It adds five Haiku 5.5 rows and restores Sonnet 5.5 low; the three operator-retired
GPT-5.4 mini rows remain unknown. Anthropic's `claude-haiku-5-5` ID and all five
effort levels (Claude Code v2.1.293+) were officially confirmed on 2026-10-08 via
[Model IDs](https://platform.claude.com/docs/en/models/haiku-5-5/overview),
[Effort](https://platform.claude.com/docs/en/build-with-claude/effort), and
[Model configuration](https://code.claude.com/docs/en/model-config).
The five host transport selectors remain unprobed; their exact request shapes
remain unverified. Unknown transport mappings remain fail-closed.

- Haiku 5.5 enters hardest-coding at xhigh; bulk-mechanical at xhigh/high/medium/low;
  triage at medium/low; taste-final at xhigh/high.
- Triage keeps Luna high first because its measured index-run cost is lower than
  Haiku medium. Within Claude, both Haiku medium and low improve on the old triage
  rows in index, cost and time. Haiku 4.5 remains only as the last low-ceiling /
  unproven-host fallback; it is no longer a value winner.
- Sonnet 5.5 xhigh now leads taste-final: it is within the existing overall and
  presentation near-tie bands of Opus 5.5 xhigh at lower cost. Opus remains behind it.
- Haiku is absent from fast-agentic: high/medium/xhigh exceed the first-token cap;
  low falls outside even the doubled AutomationBench quality-gap allowance.
  Missing MMMU-Pro / mlcrOverall prevents UI / long-context placement.
- Static candidate chains are an approximation where the cheapest acceptable row
  changes non-monotonically with caller ceilings. Preserve the calculator's
  ceiling mismatch lines below; this approval does not change the dispatch algorithm.

### Computed value picks

Generated by `python3 scripts/aa_rebaseline.py value --extract docs/reports/aa-v4.3.2-extract-2026-10-08.json`.


**hardest-coding** — Terminal-Bench 4.0, band 0.02; SciCode within 0.05; near-ties only

- codex gpt-6-astra xhigh (score 52)
- codex gpt-6.1-sol xhigh (score 51)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol medium (score 48)
- claude claude-sonnet-5-5 high (score 47)
- codex gpt-6-astra low (score 46)
- claude claude-opus-5 medium (score 45)
- codex gpt-6-sol xhigh (score 44)
- claude claude-opus-5-5 low (score 42)
- claude claude-haiku-5-5 xhigh (score 41)
- claude claude-opus-5 low (score 39)

**bulk-mechanical** — Terminal-Bench 4.0, band 0.06; minutes / task within 2.0; wide band

- codex gpt-6.1-sol medium (score 48)
- codex gpt-6.1-sol high (score 50)
- claude claude-sonnet-5-5 high (score 47)
- codex gpt-6.1-sol low (score 42)
- claude claude-haiku-5-5 xhigh (score 41)
- claude claude-haiku-5-5 high (score 38)
- claude claude-haiku-5-5 medium (score 34)
- claude claude-haiku-5-5 low (score 29)
- ceiling 51: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-sol-high
- ceiling 45: the chain gives codex/gpt-6-1-sol-low, the rule prefers claude/claude-haiku-5-5-xhigh
- ceiling 41: the chain gives claude/claude-haiku-5-5-xhigh, the rule prefers claude/claude-haiku-5-5-high
- ceiling 40: the chain gives claude/claude-haiku-5-5-high, the rule prefers claude/claude-haiku-5-5-medium
- ceiling 39: the chain gives claude/claude-haiku-5-5-high, the rule prefers claude/claude-haiku-5-5-medium
- ceiling 38: the chain gives claude/claude-haiku-5-5-high, the rule prefers claude/claude-haiku-5-5-low

**hard-judgment** — HLE, band 0.02; Briefcase analytical Elo within 150; near-ties only

- claude claude-opus-5-5 xhigh (score 56)
- claude claude-fable-5-1 xhigh (score 53)
- claude claude-opus-5-5 medium (score 51)
- claude claude-fable-5-1 medium (score 49)
- claude claude-opus-5 high (score 48)
- claude claude-opus-5 medium (score 45)
- claude claude-opus-5-5 low (score 42)
- gemini gemini-3.8-flash high (score 41)
- codex gpt-5.6-sol medium (score 39)

**taste-final** — Briefcase overall Elo, band 30; Briefcase presentation Elo within 100; near-ties only

- claude claude-sonnet-5-5 xhigh (score 52)
- claude claude-sonnet-5-5 high (score 47)
- grok grok-4.7 high (score 46)
- grok grok-4.6 high (score 44)
- claude claude-haiku-5-5 xhigh (score 41)
- claude claude-haiku-5-5 high (score 38)

**ui-draft** — MMMU-Pro, band 0.01; Terminal-Bench 4.0 within 0.05; wide band

- claude claude-opus-5-5 high (score 54)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol medium (score 48)
- claude claude-opus-5-5 low (score 42)
- gemini gemini-3.8-flash high (score 41)
- gemini gemini-3.8-flash medium (score 40)
- ceiling 55: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 54: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 50: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium

**fast-agentic** — AutomationBench, band 0.03; minutes / task within 1.0; wide band

- codex gpt-6.1-sol medium (score 48)
- codex gpt-6-sol low (score 34)
- codex gpt-6.1-sol low (score 42)
- ceiling 45: the chain gives codex/gpt-6-sol-low, the rule prefers codex/gpt-6-1-sol-low
- ceiling 44: the chain gives codex/gpt-6-sol-low, the rule prefers codex/gpt-6-1-sol-low
- ceiling 43: the chain gives codex/gpt-6-sol-low, the rule prefers codex/gpt-6-1-sol-low
- ceiling 42: the chain gives codex/gpt-6-sol-low, the rule prefers codex/gpt-6-1-sol-low

**long-context** — mlcrOverall, band 0.02; near-ties only

- claude claude-opus-5 high (score 48)
- claude claude-opus-5 medium (score 45)
- claude claude-opus-5 low (score 39)
- codex gpt-5.6-terra xhigh (score 38)
- codex gpt-5.6-luna xhigh (score 35)
- codex gpt-5.6-luna high (score 32)
- codex gpt-5.6-terra medium (score 30)

### Current lane measurements

Generated by `python3 scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v4.3.2-extract-2026-10-08.json`.
These numbers are generated directly from the merged extract and current routing table.


**hardest-coding**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 0.596 | 0.557 | not published | 3803 |
| 2 | codex gpt-6.1-sol xhigh | 51 | 0.540 | 0.557 | not published | 662 |
| 3 | claude claude-opus-5-5 medium | 51 | 0.525 | 0.593 | not published | 1627 |
| 4 | codex gpt-6.1-sol high | 50 | 0.515 | 0.558 | not published | 521 |
| 5 | codex gpt-6-astra medium | 50 | 0.495 | 0.542 | not published | 2434 |
| 6 | codex gpt-6.1-sol medium | 48 | 0.480 | 0.532 | not published | 361 |
| 7 | claude claude-fable-5-1 medium | 49 | 0.449 | 0.564 | not published | 3983 |
| 8 | claude claude-opus-5 high | 48 | 0.460 | 0.554 | not published | 4332 |
| 9 | claude claude-sonnet-5-5 high | 47 | 0.439 | 0.537 | not published | 1027 |
| 10 | codex gpt-6-astra low | 46 | 0.419 | 0.541 | not published | 1537 |
| 11 | claude claude-opus-5 medium | 45 | 0.343 | 0.515 | not published | 2732 |
| 12 | claude claude-opus-5-5 low | 42 | 0.313 | 0.586 | not published | 860 |
| 13 | claude claude-haiku-5-5 xhigh | 41 | 0.293 | 0.517 | not published | 158 |
| 14 | claude claude-sonnet-5-5 medium | 41 | 0.298 | 0.529 | not published | 622 |
| 15 | claude claude-opus-5 low | 39 | 0.263 | 0.492 | not published | 1561 |
| 16 | grok grok-4.7 high | 46 | 0.247 | 0.578 | not published | 3881 |
| 17 | grok grok-4.6 high | 44 | 0.212 | 0.565 | not published | 1963 |
| 18 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 | not published | 1623 |

**bulk-mechanical**

| # | candidate | score | Terminal-Bench 4.0 | minutes / task | index run cost ($) |
|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 48 | 0.480 | 2.6 | 361 |
| 2 | claude claude-opus-5-5 medium | 51 | 0.525 | 3.4 | 1627 |
| 3 | codex gpt-6-astra medium | 50 | 0.495 | 3.5 | 2434 |
| 4 | codex gpt-6.1-sol high | 50 | 0.515 | 4.3 | 521 |
| 5 | claude claude-sonnet-5-5 high | 47 | 0.439 | 3.8 | 1027 |
| 6 | codex gpt-6.1-sol low | 42 | 0.308 | 1.3 | 250 |
| 7 | codex gpt-6-astra low | 46 | 0.419 | 1.6 | 1537 |
| 8 | codex gpt-6-sol high | 42 | 0.263 | 2.0 | 605 |
| 9 | codex gpt-5.6-sol high | 42 | 0.207 | 3.0 | 1487 |
| 10 | claude claude-opus-5-5 low | 42 | 0.313 | 1.4 | 860 |
| 11 | claude claude-haiku-5-5 xhigh | 41 | 0.293 | 4.9 | 158 |
| 12 | claude claude-sonnet-5-5 medium | 41 | 0.298 | 2.1 | 622 |
| 13 | claude claude-haiku-5-5 high | 38 | 0.217 | 3.5 | 94 |
| 14 | claude claude-haiku-5-5 medium | 34 | 0.152 | 2.3 | 56 |
| 15 | claude claude-haiku-5-5 low | 29 | 0.126 | 1.0 | 34 |
| 16 | codex gpt-6-sol medium | 40 | 0.187 | not published | 416 |
| 17 | claude claude-opus-5 low | 39 | 0.263 | 2.7 | 1561 |
| 18 | codex gpt-6-sol low | 34 | 0.091 | 0.6 | 269 |
| 19 | gemini gemini-3.8-flash-high | 41 | 0.197 | 8.9 | 1623 |

**triage**

| # | candidate | score | index | index run cost ($) | minutes / task |
|---|---|---|---|---|---|
| 1 | codex gpt-6-luna high | 33 | 32.9 | 48 | 2.9 |
| 2 | codex gpt-5.6-luna high | 32 | 32.1 | 108 | 2.0 |
| 3 | gemini gemini-3.8-flash-low | 33 | 33.5 | not published | not published |
| 4 | claude claude-haiku-5-5 medium | 34 | 34.5 | 56 | 2.3 |
| 5 | claude claude-haiku-5-5 low | 29 | 29.4 | 34 | 1.0 |
| 6 | claude claude-sonnet-5 low | 24 | 24.3 | 653 | 2.4 |
| 7 | claude claude-haiku-4-5 | 17 | 16.9 | 594 | 2.6 |

**hard-judgment**

| # | candidate | score | HLE | Briefcase analytical Elo | CritPt | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 xhigh | 56 | 0.575 | 2107 | 0.317 | not published | 4057 |
| 2 | claude claude-fable-5-1 xhigh | 53 | 0.587 | 1935 | 0.311 | not published | 9063 |
| 3 | claude claude-opus-5-5 medium | 51 | 0.547 | 1884 | 0.277 | not published | 1627 |
| 4 | claude claude-fable-5-1 medium | 49 | 0.538 | 1776 | 0.291 | not published | 3983 |
| 5 | claude claude-opus-5 high | 48 | 0.528 | 1818 | 0.283 | not published | 4332 |
| 6 | claude claude-opus-5 medium | 45 | 0.513 | 1640 | 0.269 | not published | 2732 |
| 7 | claude claude-opus-5-5 low | 42 | 0.483 | 1442 | 0.177 | not published | 860 |
| 8 | codex gpt-6.1-sol xhigh | 51 | 0.526 | 1720 | 0.317 | not published | 662 |
| 9 | codex gpt-6-astra high | 51 | 0.531 | 1703 | 0.289 | not published | 2925 |
| 10 | grok grok-4.7 high | 46 | 0.423 | 1933 | 0.180 | not published | 3881 |
| 11 | gemini gemini-3.8-flash-high | 41 | 0.478 | 1142 | 0.183 | not published | 1623 |

**taste-final**

| # | candidate | score | Briefcase overall Elo | Briefcase presentation Elo | GDPval | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | claude claude-sonnet-5-5 xhigh | 52 | 1751 | 1643 | 0.615 | 2177 |
| 2 | claude claude-opus-5-5 xhigh | 56 | 1768 | 1640 | 0.669 | 4057 |
| 3 | claude claude-opus-5-5 high | 54 | 1689 | 1549 | 0.603 | 2172 |
| 4 | claude claude-sonnet-5-5 high | 47 | 1639 | 1490 | 0.525 | 1027 |
| 5 | claude claude-opus-5-5 medium | 51 | 1628 | 1499 | 0.543 | 1627 |
| 6 | grok grok-4.7 high | 46 | 1633 | 1503 | 0.605 | 3881 |
| 7 | grok grok-4.6 high | 44 | 1536 | 1520 | 0.561 | 1963 |
| 8 | codex gpt-6-astra xhigh | 52 | 1544 | 1503 | 0.508 | 3803 |
| 9 | claude claude-haiku-5-5 xhigh | 41 | 1533 | 1393 | 0.505 | 158 |
| 10 | claude claude-haiku-5-5 high | 38 | 1443 | 1303 | 0.460 | 94 |
| 11 | gemini gemini-3.8-flash-high | 41 | 1203 | 1219 | 0.468 | 1623 |

**consult**

| # | candidate | score | index | index run cost ($) |
|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 52.4 | 3803 |
| 2 | claude claude-opus-5-5 xhigh | 56 | 56.0 | 4057 |
| 3 | grok grok-4.7 high | 46 | 46.3 | 3881 |
| 4 | grok grok-4.6 high | 44 | 44.3 | 1963 |
| 5 | gemini gemini-3.8-flash-high | 41 | 40.9 | 1623 |

**ui-draft**

| # | candidate | score | MMMU-Pro | Terminal-Bench 4.0 | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 high | 54 | 0.858 | 0.566 | 2172 |
| 2 | codex gpt-6.1-sol high | 50 | 0.849 | 0.515 | 521 |
| 3 | claude claude-opus-5-5 medium | 51 | 0.857 | 0.525 | 1627 |
| 4 | codex gpt-6-astra medium | 50 | 0.851 | 0.495 | 2434 |
| 5 | codex gpt-6.1-sol medium | 48 | 0.839 | 0.480 | 361 |
| 6 | codex gpt-6.1-sol low | 42 | 0.831 | 0.308 | 250 |
| 7 | claude claude-opus-5-5 low | 42 | 0.847 | 0.313 | 860 |
| 8 | codex gpt-6-astra low | 46 | 0.846 | 0.419 | 1537 |
| 9 | codex gpt-6-sol medium | 40 | 0.804 | 0.187 | 416 |
| 10 | gemini gemini-3.8-flash-high | 41 | 0.856 | 0.197 | 1623 |

**long-context**

| # | candidate | score | mlcrOverall | AA-LCR | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5 high | 48 | 0.594 | 0.790 | 4332 |
| 2 | claude claude-opus-5 medium | 45 | 0.561 | 0.820 | 2732 |
| 3 | claude claude-opus-5 low | 39 | 0.539 | 0.813 | 1561 |
| 4 | codex gpt-5.6-terra xhigh | 38 | 0.217 | 0.790 | 1187 |
| 5 | gemini gemini-3.8-flash-high | 41 | 0.217 | 0.813 | 1623 |

**fast-agentic**

| # | candidate | score | AutomationBench | minutes / task | first answer token (s) | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 48 | 0.626 | 2.6 | 9 | 361 |
| 2 | codex gpt-6-astra medium | 50 | 0.646 | 3.5 | 6 | 2434 |
| 3 | codex gpt-6.1-sol low | 42 | 0.526 | 1.3 | 3 | 250 |
| 4 | codex gpt-6-sol low | 34 | 0.539 | 0.6 | 2 | 269 |
| 5 | codex gpt-6-astra low | 46 | 0.591 | 1.6 | 3 | 1537 |
| 6 | gemini gemini-3.8-flash-medium | 40 | 0.609 | not published | not published | 1100 |
| 7 | claude claude-sonnet-5-5 medium | 41 | 0.549 | 2.1 | 2 | 622 |
| 8 | claude claude-opus-5-5 low | 42 | 0.529 | 1.4 | 9 | 860 |

**live-search**

| # | candidate | score | knowledge (omniscience) | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 30.9 | not published | 3881 |
| 2 | grok grok-4.6 high | 44 | 30.5 | not published | 1963 |
| 3 | gemini gemini-3.8-flash-high | 41 | 29.6 | not published | 1623 |
| 4 | claude claude-opus-5-5 low | 42 | 38.9 | not published | 860 |

**coding-overflow**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 0.247 | 0.578 | 3881 |
| 2 | grok grok-4.6 high | 44 | 0.212 | 0.565 | 1963 |
| 3 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 | 1623 |
| 4 | kimi kimi-k3 | not scored | — | — | — |
| 5 | qwen qwen3-coder-plus | not scored | — | — | — |
| 6 | opencode - | not scored | — | — | — |

## Historical re-score — 2026-10-02 (no new routing decision)

Same-day revision `aa-v4.3.2-2026-10-02-v2` retires the three `gpt-5.4-mini` rows
with operator approval: Codex returns HTTP 400 with a ChatGPT account, although
AA still lists them. They move to `unknown_configs` without authority; the alias
and probe candidates are removed. The remaining 114 scores and their ordering
are identical to v1 (Codex 57 -> 54); `routing.yaml` does not change. Every host
must run `omnilane resign` because the snapshot id changed. v1 reports remain
historical evidence; v2 details: `docs/reports/aa-rebaseline-2026-10-02-v2.md`.

The 2026-10-02 capture keeps every ordering below except three edits; the tables in
the 2026-09-30 section still describe each lane. Full account:
`docs/reports/aa-rebaseline-2026-10-02.md`.

- AA withdrew Claude Sonnet 5.5 low. It is unscored, so it left `triage` and
  `bulk-mechanical`; Sonnet 5 low is the Claude row in `triage` again.
- `fast-agentic` now lists GPT-6.1 Sol low before GPT-6 Sol low, so a caller that can
  reach the GPT-6.1 row gets it and GPT-6 Sol low serves the callers below.
- GPT-6 Sol and GPT-6 Luna were re-measured (seven rows move by one point). Grok 4.7
  low is scored and in no chain. Gemini 4 Argon was deferred on 2026-10-02. The
  2026-10-14 operator-approved snapshot above includes its measured AA score; the value rule still
  picks it in no lane and the local CLI selector remains unconfirmed.

Regenerate the per-lane tables with
`scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v4.3.2-extract-2026-10-02.json`.

## Previous routing decision — 2026-09-30 (value-first, Claude Sonnet 5.5 and GPT-6.1 Sol added)

Anthropic released Claude Sonnet 5.5 and OpenAI released GPT-6.1 Sol, and AA
published both at max, xhigh, high, medium and low (neither has a non-reasoning
row). They join the registry as snapshot `aa-v4.3.2-2026-09-30-v1`, built from
`docs/reports/aa-v4.3.2-extract-2026-09-30.json` (captured 2026-09-30 03:26 +08:00):
117 scored rows, and the 107 earlier rows re-score unchanged. The rule is the one
of 2026-09-23 below, unchanged; `VALUE_FAMILIES` now includes both new models.

`value` on this capture changes six chains, and `triage` changes by hand. The rows
the new models displace stay right behind them until a host proves Sonnet 5.5 or
GPT-6.1 Sol with `omnilane resign`. Each displaced row sits after the new pick the
rule gives at that row's own score, so an unproven host still gets the row it got
before. `hard-judgment`'s and `consult`'s value picks, `long-context`, `live-search`
and `coding-overflow` do not change.

**What the capture lacks.**

- Sonnet 5.5 has no MMMU-Pro and neither new model has an `mlcrOverall`, so
  neither is placed in `ui-draft` (Sonnet) or `long-context` (both).
- No model has a hallucination rate, and the models added since 2026-09-17 still
  have no GPQA.
- AA again lists no time per task or first-token time for GPT-6 Sol medium and
  Luna medium. This capture was not filled from an earlier one, so `value` cannot
  place GPT-6 Sol medium in `fast-agentic`; it stays in `bulk-mechanical` and
  `ui-draft` where the chain already had it.
- GPT-6 Sol high now waits 15 s for its first answer token (10 s on 2026-09-27),
  over the `fast-agentic` cap.

**Value picks** (output of
`scripts/aa_rebaseline.py value --extract docs/reports/aa-v4.3.2-extract-2026-09-30.json`):

**hardest-coding** — Terminal-Bench 4.0, band 0.02; SciCode within 0.05; near-ties only

- codex gpt-6-astra xhigh (score 52)
- codex gpt-6.1-sol xhigh (score 51)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol medium (score 48)
- claude claude-sonnet-5-5 high (score 47)
- codex gpt-6-astra low (score 46)
- claude claude-opus-5 medium (score 45)
- claude claude-opus-5-5 low (score 42)
- claude claude-sonnet-5-5 medium (score 41)
- claude claude-opus-5 low (score 39)

**bulk-mechanical** — Terminal-Bench 4.0, band 0.06; minutes / task within 2.0; wide band

- codex gpt-6.1-sol medium (score 48)
- codex gpt-6.1-sol high (score 50)
- claude claude-sonnet-5-5 high (score 47)
- codex gpt-6.1-sol low (score 42)
- claude claude-sonnet-5-5 medium (score 41)
- claude claude-sonnet-5-5 low (score 36)
- codex gpt-6-sol low (score 34)
- ceiling 51: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-sol-high
- ceiling 38: the chain gives claude/claude-sonnet-5-5-low, the rule prefers codex/gpt-6-sol-low

**hard-judgment** — HLE, band 0.02; Briefcase analytical Elo within 150; near-ties only

- claude claude-opus-5-5 xhigh (score 56)
- claude claude-fable-5-1 xhigh (score 53)
- claude claude-opus-5-5 medium (score 51)
- claude claude-fable-5-1 medium (score 49)
- claude claude-opus-5 high (score 48)
- claude claude-opus-5 medium (score 45)
- claude claude-opus-5-5 low (score 42)
- codex gpt-5.6-sol medium (score 39)

**taste-final** — Briefcase overall Elo, band 30; Briefcase presentation Elo within 100; near-ties only

- claude claude-opus-5-5 xhigh (score 56)
- claude claude-sonnet-5-5 xhigh (score 52)
- claude claude-sonnet-5-5 high (score 47)
- grok grok-4.7 high (score 46)
- grok grok-4.6 high (score 44)
- grok grok-4.6 medium (score 43)
- claude claude-sonnet-5-5 medium (score 41)
- codex gpt-5.6-terra xhigh (score 38)

**ui-draft** — MMMU-Pro, band 0.01; Terminal-Bench 4.0 within 0.05; wide band

- claude claude-opus-5-5 high (score 54)
- codex gpt-6.1-sol high (score 50)
- codex gpt-6.1-sol medium (score 48)
- codex gpt-6.1-sol low (score 42)
- codex gpt-6-sol medium (score 40)
- ceiling 55: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 54: the chain gives claude/claude-opus-5-5-high, the rule prefers codex/gpt-6-1-sol-high
- ceiling 50: the chain gives codex/gpt-6-1-sol-high, the rule prefers codex/gpt-6-1-sol-medium
- ceiling 49: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-sol-low
- ceiling 48: the chain gives codex/gpt-6-1-sol-medium, the rule prefers codex/gpt-6-1-sol-low

**fast-agentic** — AutomationBench, band 0.03; minutes / task within 1.0; wide band

- codex gpt-6.1-sol medium (score 48)
- codex gpt-6-sol low (score 34)
- codex gpt-6.1-sol low (score 42)
- ceiling 45: the chain gives codex/gpt-6-sol-low, the rule prefers codex/gpt-6-1-sol-low
- ceiling 44: the chain gives codex/gpt-6-sol-low, the rule prefers codex/gpt-6-1-sol-low
- ceiling 43: the chain gives codex/gpt-6-sol-low, the rule prefers codex/gpt-6-1-sol-low
- ceiling 42: the chain gives codex/gpt-6-sol-low, the rule prefers codex/gpt-6-1-sol-low

**long-context** — mlcrOverall, band 0.02; near-ties only

- claude claude-opus-5 high (score 48)
- claude claude-opus-5 medium (score 45)
- claude claude-opus-5 low (score 39)
- codex gpt-5.6-terra xhigh (score 38)
- codex gpt-5.6-luna xhigh (score 35)
- codex gpt-5.6-luna high (score 32)
- codex gpt-5.6-terra medium (score 30)

**Chains and their measurements** (output of
`scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v4.3.2-extract-2026-09-30.json`):

**hardest-coding**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 0.596 | 0.557 | not published | 3803 |
| 2 | codex gpt-6.1-sol xhigh | 51 | 0.540 | 0.557 | not published | 662 |
| 3 | claude claude-opus-5-5 medium | 51 | 0.525 | 0.593 | not published | 1627 |
| 4 | codex gpt-6.1-sol high | 50 | 0.515 | 0.558 | not published | 521 |
| 5 | codex gpt-6-astra medium | 50 | 0.495 | 0.542 | not published | 2434 |
| 6 | codex gpt-6.1-sol medium | 48 | 0.480 | 0.532 | not published | 361 |
| 7 | claude claude-fable-5-1 medium | 49 | 0.449 | 0.564 | not published | 3983 |
| 8 | claude claude-opus-5 high | 48 | 0.460 | 0.554 | not published | 4332 |
| 9 | claude claude-sonnet-5-5 high | 47 | 0.439 | 0.537 | not published | 1176 |
| 10 | codex gpt-6-astra low | 46 | 0.419 | 0.541 | not published | 1537 |
| 11 | claude claude-opus-5 medium | 45 | 0.343 | 0.515 | not published | 2732 |
| 12 | claude claude-opus-5-5 low | 42 | 0.313 | 0.586 | not published | 860 |
| 13 | claude claude-sonnet-5-5 medium | 41 | 0.298 | 0.529 | not published | 701 |
| 14 | claude claude-opus-5 low | 39 | 0.263 | 0.492 | not published | 1561 |
| 15 | grok grok-4.7 high | 46 | 0.247 | 0.578 | not published | 3881 |
| 16 | grok grok-4.6 high | 44 | 0.212 | 0.565 | not published | 2352 |
| 17 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 | not published | 1623 |

**bulk-mechanical**

| # | candidate | score | Terminal-Bench 4.0 | minutes / task | index run cost ($) |
|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 48 | 0.480 | 2.1 | 361 |
| 2 | claude claude-opus-5-5 medium | 51 | 0.525 | 3.6 | 1627 |
| 3 | codex gpt-6-astra medium | 50 | 0.495 | 3.4 | 2434 |
| 4 | codex gpt-6.1-sol high | 50 | 0.515 | 3.4 | 521 |
| 5 | claude claude-sonnet-5-5 high | 47 | 0.439 | 3.8 | 1176 |
| 6 | codex gpt-6.1-sol low | 42 | 0.308 | 0.9 | 250 |
| 7 | codex gpt-6-astra low | 46 | 0.419 | 1.5 | 1537 |
| 8 | codex gpt-6-sol high | 43 | 0.263 | 2.5 | 610 |
| 9 | codex gpt-5.6-sol high | 42 | 0.207 | 2.9 | 1487 |
| 10 | claude claude-opus-5-5 low | 42 | 0.313 | 1.4 | 860 |
| 11 | claude claude-sonnet-5-5 medium | 41 | 0.298 | 2.3 | 701 |
| 12 | claude claude-sonnet-5-5 low | 36 | 0.207 | 1.7 | 544 |
| 13 | codex gpt-6-sol medium | 40 | 0.187 | not published | 416 |
| 14 | claude claude-opus-5 low | 39 | 0.263 | 2.9 | 1561 |
| 15 | codex gpt-6-sol low | 34 | 0.091 | 0.8 | 268 |
| 16 | gemini gemini-3.8-flash-high | 41 | 0.197 | 4.9 | 1623 |

**triage**

| # | candidate | score | index | index run cost ($) | minutes / task |
|---|---|---|---|---|---|
| 1 | codex gpt-6-luna high | 32 | 32.1 | 48 | 2.5 |
| 2 | codex gpt-5.6-luna high | 32 | 32.1 | 108 | 2.1 |
| 3 | gemini gemini-3.8-flash-low | 33 | 33.5 | not published | not published |
| 4 | claude claude-sonnet-5-5 low | 36 | 35.8 | 544 | 1.7 |
| 5 | claude claude-sonnet-5 low | 24 | 24.3 | 653 | 2.6 |
| 6 | claude claude-haiku-4-5 | 17 | 16.9 | 594 | 2.9 |

**hard-judgment**

| # | candidate | score | HLE | Briefcase analytical Elo | CritPt | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 xhigh | 56 | 0.575 | 2151 | 0.317 | not published | 4057 |
| 2 | claude claude-fable-5-1 xhigh | 53 | 0.587 | 1971 | 0.311 | not published | 9063 |
| 3 | claude claude-opus-5-5 medium | 51 | 0.547 | 1925 | 0.277 | not published | 1627 |
| 4 | claude claude-fable-5-1 medium | 49 | 0.538 | 1817 | 0.291 | not published | 3983 |
| 5 | claude claude-opus-5 high | 48 | 0.528 | 1855 | 0.283 | not published | 4332 |
| 6 | claude claude-opus-5 medium | 45 | 0.513 | 1665 | 0.269 | not published | 2732 |
| 7 | claude claude-opus-5-5 low | 42 | 0.483 | 1459 | 0.177 | not published | 860 |
| 8 | codex gpt-6.1-sol xhigh | 51 | 0.526 | 1720 | 0.317 | not published | 662 |
| 9 | codex gpt-6-astra high | 51 | 0.531 | 1703 | 0.289 | not published | 2925 |
| 10 | grok grok-4.7 high | 46 | 0.423 | 1948 | 0.180 | not published | 3881 |
| 11 | gemini gemini-3.8-flash-high | 41 | 0.478 | 1151 | 0.183 | not published | 1623 |

**taste-final**

| # | candidate | score | Briefcase overall Elo | Briefcase presentation Elo | GDPval | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 xhigh | 56 | 1780 | 1640 | 0.660 | 4057 |
| 2 | claude claude-sonnet-5-5 xhigh | 52 | 1746 | 1597 | 0.612 | 2738 |
| 3 | claude claude-opus-5-5 high | 54 | 1704 | 1555 | 0.596 | 2172 |
| 4 | claude claude-sonnet-5-5 high | 47 | 1634 | 1485 | 0.509 | 1176 |
| 5 | claude claude-opus-5-5 medium | 51 | 1642 | 1504 | 0.538 | 1627 |
| 6 | grok grok-4.7 high | 46 | 1637 | 1501 | 0.597 | 3881 |
| 7 | grok grok-4.6 high | 44 | 1539 | 1517 | 0.553 | 2352 |
| 8 | codex gpt-6-astra xhigh | 52 | 1544 | 1503 | 0.508 | 3803 |
| 9 | gemini gemini-3.8-flash-high | 41 | 1202 | 1200 | 0.456 | 1623 |

**consult**

| # | candidate | score | index | index run cost ($) |
|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 52.4 | 3803 |
| 2 | claude claude-opus-5-5 xhigh | 56 | 56.0 | 4057 |
| 3 | grok grok-4.7 high | 46 | 46.3 | 3881 |
| 4 | grok grok-4.6 high | 44 | 44.3 | 2352 |
| 5 | gemini gemini-3.8-flash-high | 41 | 40.9 | 1623 |

**ui-draft**

| # | candidate | score | MMMU-Pro | Terminal-Bench 4.0 | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 high | 54 | 0.858 | 0.566 | 2172 |
| 2 | codex gpt-6.1-sol high | 50 | 0.849 | 0.515 | 521 |
| 3 | claude claude-opus-5-5 medium | 51 | 0.857 | 0.525 | 1627 |
| 4 | codex gpt-6-astra medium | 50 | 0.851 | 0.495 | 2434 |
| 5 | codex gpt-6.1-sol medium | 48 | 0.839 | 0.480 | 361 |
| 6 | codex gpt-6.1-sol low | 42 | 0.831 | 0.308 | 250 |
| 7 | claude claude-opus-5-5 low | 42 | 0.847 | 0.313 | 860 |
| 8 | codex gpt-6-astra low | 46 | 0.846 | 0.419 | 1537 |
| 9 | codex gpt-6-sol medium | 40 | 0.806 | 0.187 | 416 |
| 10 | gemini gemini-3.8-flash-high | 41 | 0.856 | 0.197 | 1623 |

**long-context**

| # | candidate | score | mlcrOverall | AA-LCR | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5 high | 48 | 0.594 | 0.790 | 4332 |
| 2 | claude claude-opus-5 medium | 45 | 0.561 | 0.820 | 2732 |
| 3 | claude claude-opus-5 low | 39 | 0.539 | 0.813 | 1561 |
| 4 | codex gpt-5.6-terra xhigh | 38 | 0.217 | 0.790 | 1187 |
| 5 | gemini gemini-3.8-flash-high | 41 | 0.217 | 0.813 | 1623 |

**fast-agentic**

| # | candidate | score | AutomationBench | minutes / task | first answer token (s) | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6.1-sol medium | 48 | 0.626 | 2.1 | 5 | 361 |
| 2 | codex gpt-6-astra medium | 50 | 0.646 | 3.4 | 5 | 2434 |
| 3 | codex gpt-6-sol low | 34 | 0.539 | 0.8 | 2 | 268 |
| 4 | codex gpt-6.1-sol low | 42 | 0.526 | 0.9 | 2 | 250 |
| 5 | codex gpt-6-astra low | 46 | 0.591 | 1.5 | 3 | 1537 |
| 6 | gemini gemini-3.8-flash-medium | 40 | 0.609 | not published | not published | 1100 |
| 7 | claude claude-sonnet-5-5 medium | 41 | 0.529 | 2.3 | 1 | 701 |
| 8 | claude claude-opus-5-5 low | 42 | 0.529 | 1.4 | 12 | 860 |

**live-search**

| # | candidate | score | knowledge (omniscience) | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 30.9 | not published | 3881 |
| 2 | grok grok-4.6 high | 44 | 30.5 | not published | 2352 |
| 3 | gemini gemini-3.8-flash-high | 41 | 29.6 | not published | 1623 |
| 4 | claude claude-opus-5-5 low | 42 | 38.9 | not published | 860 |

**coding-overflow**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 0.247 | 0.578 | 3881 |
| 2 | grok grok-4.6 high | 44 | 0.212 | 0.565 | 2352 |
| 3 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 | 1623 |
| 4 | kimi kimi-k3 | not scored | — | — | — |
| 5 | qwen qwen3-coder-plus | not scored | — | — | — |
| 6 | opencode - | not scored | — | — | — |

Why each changed lane is ordered this way:

- **hardest-coding.** Astra xhigh (0.596, $3803) still leads. Below it GPT-6.1 Sol
  xhigh (0.540, $662), high (0.515, $521) and medium (0.480, $361) are each within
  a near-tie of the best row at their ceiling for a fraction of the money. Opus 5.5
  medium, Astra medium, Fable medium and Opus 5 high stand behind them. Sonnet 5.5
  high (0.439, $1176) and medium (0.298, $701) take the rungs at 47 and 41.
- **bulk-mechanical.** GPT-6.1 Sol medium (0.480, 2.1 min, $361) is within twice
  the band of Astra xhigh at under a tenth of the cost, so it leads. Opus 5.5
  medium and Astra medium stand behind it. GPT-6.1 Sol low (0.308, 0.9 min, $250)
  replaces the Astra low, GPT-6 Sol high, GPT-5.6 Sol high and Opus 5.5 low rungs,
  which stay behind it. Sonnet 5.5 medium and low are the quick Claude rows, and
  GPT-6 Sol low (0.091, 0.8 min, $268) is the floor.
- **triage** is bought by the run. Sonnet 5.5 low (35.8, $544) outscores Sonnet 5
  low (24.3, $653) for less money and a shorter step, so it replaces it as the
  Claude row. GPT-6.1 Sol low (42.1, $250) costs five times GPT-6 Luna high and is
  not placed.
- **hard-judgment.** The value picks are unchanged. GPT-6.1 Sol xhigh (HLE 0.526,
  analytical 1720, $662) is within a near-tie of Astra high (0.531, 1703, $2925),
  so it becomes the Codex row, with Astra high behind it.
- **taste-final.** Sonnet 5.5 xhigh (1746, $2738) is graded above Opus 5.5 high
  (1704), and Sonnet 5.5 high (1634, $1176) is within a near-tie of Opus 5.5 medium
  (1642, $1627) for less. Both Opus rows stay behind the Sonnet rows. GPT-6.1 Sol
  xhigh (1507) is more than a near-tie below Astra xhigh (1544), so Astra stays
  the Codex row.
- **ui-draft.** Opus 5.5 high still leads. GPT-6.1 Sol high (0.849, $521), medium
  (0.839, $361) and low (0.831, $250) are the picks below it, with Opus 5.5 medium,
  Astra medium, Opus 5.5 low and Astra low behind them. For ceilings 48 to 50 and
  54 to 55 the rule prefers a still cheaper row; the chain gives the better one.
- **fast-agentic.** GPT-6.1 Sol medium (0.626, 2.1 min, 5 s, $361) leads; its high
  row scores 0.645 but waits 57 s for the first token. Astra medium (0.646, 5 s),
  the pick on this capture without GPT-6.1 Sol, stands behind it. GPT-6 Sol high
  (15 s) and GPT-6 Sol medium (no published speed) leave the chain. Sonnet 5.5
  medium (0.529, 1 s, $701) is level with Opus 5.5 low (0.529, 12 s, $860) and
  replaces it as the Claude row. For ceilings 42 to 45 the rule prefers GPT-6.1
  Sol low; the chain gives GPT-6 Sol low.

The 2026-09-23 value-first chains can be regenerated from the routing.yaml of commit
1230085 with
`scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v4.3.2-extract-2026-09-27.json`.

## Previous routing decision — 2026-09-23, second snapshot (value-first, GPT-6 Sol and Luna added)

**2026-09-27 refresh (0.50.0).** The registry moved to snapshot `aa-v4.3.2-2026-09-27-v1`
from `docs/reports/aa-v4.3.2-extract-2026-09-27.json`. Every score is unchanged;
AA re-measured speed, and Opus 5.5 max gained an `mlcrOverall` (0.667). AA had
withdrawn the time per task and first-token time of GPT-6 Sol medium and Luna medium
since 2026-09-26; `scripts/aa_rebaseline.py fill` gave both back their 2026-09-23 09:03
figures, and the extract lists the four filled fields under
`filled_from_earlier_capture`. `value` gives the same picks as on 2026-09-23, so no
chain changed. The tables below are regenerated from the 2026-09-27 capture; the rule,
the picks and the reasons further down stand as written.

`routing.yaml` was rewritten again on 2026-09-23, this time value-first, after
OpenAI released GPT-6 Sol and GPT-6 Luna and AA published them. The registry
snapshot is `aa-v4.3.2-2026-09-23-v2` (107 scored rows; the 95 earlier rows
re-score unchanged).

**The rule.** Each lane names one measurement that fits its kind of work. For
every caller ceiling, take the rows that ceiling can reach and the best of them on
that measurement; among the rows *close* to it, the cheapest wins (cost is AA's
cost to run its whole index at API prices). The chain lists those picks from the
highest ceiling down, so the first candidate any caller can reach is the
best-value one it can reach. "Close" means:

- a near-tie on the measurement in the quality-critical lanes (hardest-coding,
  hard-judgment, taste-final, long-context, coding-overflow);
- in the throughput lanes, either a near-tie or a gap up to twice that size at
  half the cost or less;
- in every lane, a cheaper row may not give up more than a set amount on the
  lane's second measurement;
- in fast-agentic, rows slower than 10 s to their first answer token are not
  candidates at all.

max rows are not candidates: wherever max is ahead of the same model's xhigh
row, it costs far more for it. After the value picks, a chain may add rows that
the rule does not pick: the GPT-5.6 or Astra row that stands in until a host
proves a new GPT-6 row, and the other vendors' best rows at the end, so that a
host with one subscription still gets a full chain.

The picks are computed, not chosen by hand:
`scripts/aa_rebaseline.py value --extract docs/reports/aa-v4.3.2-extract-2026-09-23-0903.json`
prints them per lane, with the band, the second measurement, and every ceiling
where a chain cannot express the rule. That happens when the rule prefers a
cheaper row for a narrow ceiling range while a better row sits above it; the
chain then gives the better row. The bands are in `VALUE_LANES` in that script.
The tables below come from
`scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v4.3.2-extract-2026-09-23-0903.json`,
a capture of the AA page at 09:03 on 2026-09-23.

**What the capture lacks.**

- AA publishes no GPQA result for any model added since 2026-09-17: Opus 5.5,
  Grok 4.7, and GPT-6 Sol and Luna.
- No model has a hallucination rate in this capture.
- Opus 5.5 has no `mlcrOverall`, and its max row has no time per task.
- GPT-6 Sol and Luna have not been probed on any host yet. The capture came
  while the Codex quota was exhausted, and `omnilane resign` can only prove them
  once it resets. Until then, the chains serve the row behind them.

The measurement notes of the previous decision below still apply.

**Value picks** (output of `value`):

**hardest-coding** — Terminal-Bench 4.0, band 0.02; SciCode within 0.05; near-ties only

- codex gpt-6-astra xhigh (score 52)
- claude claude-opus-5-5 medium (score 51)
- codex gpt-6-astra medium (score 50)
- claude claude-fable-5-1 medium (score 49)
- claude claude-opus-5 high (score 48)
- codex gpt-6-astra low (score 46)
- claude claude-opus-5 medium (score 45)
- claude claude-opus-5-5 low (score 42)
- claude claude-opus-5 low (score 39)

**bulk-mechanical** — Terminal-Bench 4.0, band 0.06; minutes / task within 2.0; wide band

- claude claude-opus-5-5 medium (score 51)
- codex gpt-6-astra medium (score 50)
- codex gpt-6-astra low (score 46)
- codex gpt-6-sol high (score 43)
- claude claude-opus-5-5 low (score 42)
- codex gpt-6-sol medium (score 40)
- claude claude-opus-5 low (score 39)
- codex gpt-6-luna low (score 21)

**hard-judgment** — HLE, band 0.02; Briefcase analytical Elo within 150; near-ties only

- claude claude-opus-5-5 xhigh (score 56)
- claude claude-fable-5-1 xhigh (score 53)
- claude claude-opus-5-5 medium (score 51)
- claude claude-fable-5-1 medium (score 49)
- claude claude-opus-5 high (score 48)
- claude claude-opus-5 medium (score 45)
- claude claude-opus-5-5 low (score 42)
- codex gpt-5.6-sol medium (score 39)

**taste-final** — Briefcase overall Elo, band 30; Briefcase presentation Elo within 100; near-ties only

- claude claude-opus-5-5 xhigh (score 56)
- claude claude-opus-5-5 high (score 54)
- claude claude-opus-5-5 medium (score 51)
- grok grok-4.7 high (score 46)
- grok grok-4.6 high (score 44)
- grok grok-4.6 medium (score 43)
- codex gpt-5.6-sol high (score 42)
- codex gpt-5.6-terra xhigh (score 38)

**ui-draft** — MMMU-Pro, band 0.01; Terminal-Bench 4.0 within 0.05; wide band

- claude claude-opus-5-5 high (score 54)
- claude claude-opus-5-5 medium (score 51)
- codex gpt-6-astra medium (score 50)
- claude claude-opus-5-5 low (score 42)
- codex gpt-6-sol medium (score 40)
- ceiling 55: the chain gives claude/claude-opus-5-5-high, the rule prefers claude/claude-opus-5-5-medium
- ceiling 54: the chain gives claude/claude-opus-5-5-high, the rule prefers claude/claude-opus-5-5-medium

**fast-agentic** — AutomationBench, band 0.03; minutes / task within 1.0; wide band

- codex gpt-6-sol high (score 43)
- codex gpt-6-sol medium (score 40)
- codex gpt-6-sol low (score 34)
- ceiling 45: the chain gives codex/gpt-6-sol-high, the rule prefers codex/gpt-6-sol-medium
- ceiling 44: the chain gives codex/gpt-6-sol-high, the rule prefers codex/gpt-6-sol-medium
- ceiling 43: the chain gives codex/gpt-6-sol-high, the rule prefers codex/gpt-6-sol-medium

**long-context** — mlcrOverall, band 0.02; near-ties only

- claude claude-opus-5 high (score 48)
- claude claude-opus-5 medium (score 45)
- claude claude-opus-5 low (score 39)
- codex gpt-5.6-terra xhigh (score 38)
- codex gpt-5.6-luna xhigh (score 35)
- codex gpt-5.6-luna high (score 32)
- codex gpt-5.6-terra medium (score 30)

**Chains and their measurements** (output of `lanes` on the 2026-09-27 capture):

**hardest-coding**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 0.596 | 0.557 | not published | 3803 |
| 2 | claude claude-opus-5-5 medium | 51 | 0.525 | 0.593 | not published | 1627 |
| 3 | codex gpt-6-astra medium | 50 | 0.495 | 0.542 | not published | 2434 |
| 4 | claude claude-fable-5-1 medium | 49 | 0.449 | 0.564 | not published | 3983 |
| 5 | claude claude-opus-5 high | 48 | 0.460 | 0.554 | not published | 4332 |
| 6 | codex gpt-6-astra low | 46 | 0.419 | 0.541 | not published | 1537 |
| 7 | claude claude-opus-5 medium | 45 | 0.343 | 0.515 | not published | 2732 |
| 8 | claude claude-opus-5-5 low | 42 | 0.313 | 0.586 | not published | 860 |
| 9 | claude claude-opus-5 low | 39 | 0.263 | 0.492 | not published | 1561 |
| 10 | grok grok-4.7 high | 46 | 0.247 | 0.578 | not published | 3881 |
| 11 | grok grok-4.6 high | 44 | 0.212 | 0.565 | not published | 2352 |
| 12 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 | not published | 1623 |

**bulk-mechanical**

| # | candidate | score | Terminal-Bench 4.0 | minutes / task | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 medium | 51 | 0.525 | 3.2 | 1627 |
| 2 | codex gpt-6-astra medium | 50 | 0.495 | 2.9 | 2434 |
| 3 | codex gpt-6-astra low | 46 | 0.419 | 1.4 | 1537 |
| 4 | codex gpt-6-sol high | 43 | 0.263 | 2.0 | 610 |
| 5 | codex gpt-5.6-sol high | 42 | 0.207 | 2.7 | 1487 |
| 6 | claude claude-opus-5-5 low | 42 | 0.313 | 1.3 | 860 |
| 7 | codex gpt-6-sol medium | 40 | 0.187 | 1.0 | 417 |
| 8 | claude claude-opus-5 low | 39 | 0.263 | 2.5 | 1561 |
| 9 | gemini gemini-3.8-flash-high | 41 | 0.197 | 3.5 | 1623 |

**triage**

| # | candidate | score | index | index run cost ($) | minutes / task |
|---|---|---|---|---|---|
| 1 | codex gpt-6-luna high | 32 | 32.1 | 48 | 2.5 |
| 2 | codex gpt-5.6-luna high | 32 | 32.1 | 108 | 1.9 |
| 3 | gemini gemini-3.8-flash-low | 33 | 33.5 | not published | not published |
| 4 | claude claude-sonnet-5 low | 24 | 24.3 | 653 | 2.5 |
| 5 | claude claude-haiku-4-5 | 17 | 16.9 | 524 | 2.8 |

**hard-judgment**

| # | candidate | score | HLE | Briefcase analytical Elo | CritPt | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 xhigh | 56 | 0.575 | 2151 | 0.317 | not published | 4057 |
| 2 | claude claude-fable-5-1 xhigh | 53 | 0.587 | 1971 | 0.311 | not published | 9063 |
| 3 | claude claude-opus-5-5 medium | 51 | 0.547 | 1925 | 0.277 | not published | 1627 |
| 4 | claude claude-fable-5-1 medium | 49 | 0.538 | 1817 | 0.291 | not published | 3983 |
| 5 | claude claude-opus-5 high | 48 | 0.528 | 1855 | 0.283 | not published | 4332 |
| 6 | claude claude-opus-5 medium | 45 | 0.513 | 1665 | 0.269 | not published | 2732 |
| 7 | claude claude-opus-5-5 low | 42 | 0.483 | 1459 | 0.177 | not published | 860 |
| 8 | codex gpt-6-astra high | 51 | 0.531 | 1703 | 0.289 | not published | 2925 |
| 9 | grok grok-4.7 high | 46 | 0.423 | 1948 | 0.180 | not published | 3881 |
| 10 | gemini gemini-3.8-flash-high | 41 | 0.478 | 1151 | 0.183 | not published | 1623 |

**taste-final**

| # | candidate | score | Briefcase overall Elo | Briefcase presentation Elo | GDPval | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 xhigh | 56 | 1780 | 1640 | 0.660 | 4057 |
| 2 | claude claude-opus-5-5 high | 54 | 1704 | 1555 | 0.596 | 2172 |
| 3 | claude claude-opus-5-5 medium | 51 | 1642 | 1504 | 0.538 | 1627 |
| 4 | grok grok-4.7 high | 46 | 1637 | 1501 | 0.597 | 3881 |
| 5 | grok grok-4.6 high | 44 | 1539 | 1517 | 0.553 | 2352 |
| 6 | codex gpt-6-astra xhigh | 52 | 1544 | 1503 | 0.508 | 3803 |
| 7 | gemini gemini-3.8-flash-high | 41 | 1202 | 1200 | 0.456 | 1623 |

**consult**

| # | candidate | score | index | index run cost ($) |
|---|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 52.4 | 3803 |
| 2 | claude claude-opus-5-5 xhigh | 56 | 56.0 | 4057 |
| 3 | grok grok-4.7 high | 46 | 46.3 | 3881 |
| 4 | grok grok-4.6 high | 44 | 44.3 | 2352 |
| 5 | gemini gemini-3.8-flash-high | 41 | 40.9 | 1623 |

**ui-draft**

| # | candidate | score | MMMU-Pro | Terminal-Bench 4.0 | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 high | 54 | 0.858 | 0.566 | 2172 |
| 2 | claude claude-opus-5-5 medium | 51 | 0.857 | 0.525 | 1627 |
| 3 | codex gpt-6-astra medium | 50 | 0.851 | 0.495 | 2434 |
| 4 | claude claude-opus-5-5 low | 42 | 0.847 | 0.313 | 860 |
| 5 | codex gpt-6-sol medium | 40 | 0.806 | 0.187 | 417 |
| 6 | codex gpt-6-astra low | 46 | 0.846 | 0.419 | 1537 |
| 7 | gemini gemini-3.8-flash-high | 41 | 0.856 | 0.197 | 1623 |

**long-context**

| # | candidate | score | mlcrOverall | AA-LCR | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5 high | 48 | 0.594 | 0.790 | 4332 |
| 2 | claude claude-opus-5 medium | 45 | 0.561 | 0.820 | 2732 |
| 3 | claude claude-opus-5 low | 39 | 0.539 | 0.813 | 1561 |
| 4 | codex gpt-5.6-terra xhigh | 38 | 0.217 | 0.790 | 1187 |
| 5 | gemini gemini-3.8-flash-high | 41 | 0.217 | 0.813 | 1623 |

**fast-agentic**

| # | candidate | score | AutomationBench | minutes / task | first answer token (s) | index run cost ($) |
|---|---|---|---|---|---|---|
| 1 | codex gpt-6-sol high | 43 | 0.601 | 2.0 | 10 | 610 |
| 2 | codex gpt-6-sol medium | 40 | 0.580 | 1.0 | 2 | 417 |
| 3 | codex gpt-6-sol low | 34 | 0.539 | 0.7 | 2 | 268 |
| 4 | codex gpt-6-astra low | 46 | 0.591 | 1.4 | 3 | 1537 |
| 5 | gemini gemini-3.8-flash-medium | 40 | 0.609 | not published | not published | 1100 |
| 6 | claude claude-opus-5-5 low | 42 | 0.529 | 1.3 | 6 | 860 |

**live-search**

| # | candidate | score | knowledge (omniscience) | hallucination rate | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 30.9 | not published | 3881 |
| 2 | grok grok-4.6 high | 44 | 30.5 | not published | 2352 |
| 3 | gemini gemini-3.8-flash-high | 41 | 29.6 | not published | 1623 |
| 4 | claude claude-opus-5-5 low | 42 | 38.9 | not published | 860 |

**coding-overflow**

| # | candidate | score | Terminal-Bench 4.0 | SciCode | index run cost ($) |
|---|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 0.247 | 0.578 | 3881 |
| 2 | grok grok-4.6 high | 44 | 0.212 | 0.565 | 2352 |
| 3 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 | 1623 |
| 4 | kimi kimi-k3 | not scored | — | — | — |
| 5 | qwen qwen3-coder-plus | not scored | — | — | — |
| 6 | opencode - | not scored | — | — | — |

Why each lane is ordered this way:

- **hardest-coding** (Terminal-Bench 4.0; SciCode second; near-ties only). Astra
  xhigh ties Opus 5.5 xhigh on 4.0 (0.596 each) at a lower score and a lower run
  cost ($3803 against $4057), so every caller that can reach it gets it. Opus 5.5
  high (0.566) trails it by more than a near-tie. For callers below Astra xhigh,
  Opus 5.5 medium (0.525, $1627) is within a near-tie of Astra high (0.540,
  $2925) and ahead on SciCode (0.593 against 0.554), so it takes that rung. The
  rest of the ladder is Astra medium, Fable medium, Opus 5 high, Astra low and the
  Opus low rows.
- **bulk-mechanical** (4.0; time per task second; wide band). Opus 5.5 medium
  (0.525, 3.2 min, $1627) is within twice the band of Astra xhigh (0.596, 5.2 min,
  $3803) at under half the cost, so it leads. GPT-6 Sol high (0.263, 1.4 min,
  $610) is the cheap fast rung. GPT-5.6 Sol high stays behind it until a host
  proves GPT-6 Sol.
- **triage** is bought by the run. GPT-6 Luna high matches GPT-5.6 Luna high on
  the index (32.1 each) for $48 against $108. The older row stays behind it until
  a host proves GPT-6 Luna.
- **hard-judgment** (HLE; Briefcase analytical Elo second; near-ties only). Opus
  5.5 xhigh (0.575, $4057) is within a near-tie of Fable xhigh (0.587, $9063) at
  under half the money, and it leads analytical Elo (2151 against 1971). Fable
  xhigh is ahead of Opus 5.5 high (0.556) by more than a near-tie, so callers
  scoring 53 to 55 get Fable xhigh. Below that come Opus 5.5 medium (0.547,
  $1627), Fable medium and the Opus 5 ladder. Astra high is Codex's best-value
  row and closes the chain with Grok 4.7 and Flash.
- **taste-final** (Briefcase overall Elo; presentation second; near-ties only).
  Opus 5.5 xhigh, high and medium (1780, 1704, 1642) are each graded above
  everything else the same ceiling reaches, for less than the Opus 5 and Fable
  rows they displace. Grok 4.7 high (1644) serves callers below Opus 5.5 medium.
- **ui-draft** (MMMU-Pro; 4.0 second; wide band). MMMU-Pro is near-saturated
  (0.846–0.877 across the top). Opus 5.5 high (0.858, 4.0 0.566, $2172) is within
  the band of everything above it and codes close enough to it. For ceilings 54
  and 55 the rule would prefer the still cheaper Opus 5.5 medium; the chain gives
  high.
- **long-context** (`mlcrOverall`; near-ties only). Opus 5 high (0.594), medium
  (0.561) and low (0.539) are more than a near-tie apart, so the ladder stays
  quality-ordered. Terra xhigh replaces Terra max as the Codex row because max
  rows are explicit-only. Opus 5.5 has no `mlcrOverall` and is not placed.
- **fast-agentic** (AutomationBench; time per task second; 10 s first-token cap).
  GPT-6 Sol high (0.601, 1.4 min, 10 s, $610) leads. Its xhigh row scores 0.617
  but waits 47 s for the first token and falls outside the cap. Sol medium and low
  are the faster, cheaper rungs. Astra low stays behind them until a host proves
  GPT-6 Sol.
- **live-search**: Grok stays first as the only native X source. The Claude
  fallback moves to Opus 5.5 low (omniscience 38.9, $860), which is within a
  near-tie of medium (40.3, $1627).
- **coding-overflow** has no Codex row by design. Grok 4.7 high is within a
  near-tie of its xhigh row for less and stays first.
- **consult** is not a value lane: it lists each vendor's strongest generally
  reachable row below max.

The previous best-first chains can be regenerated from the routing.yaml of commit
d81bc0a with
`scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v4.3.2-extract-2026-09-23.json`.

## Previous routing decision — 2026-09-23, first snapshot (best-first, Claude Opus 5.5 added)

`routing.yaml` was rewritten on 2026-09-22, not amended, and on 2026-09-23 Claude
Opus 5.5 was placed into it on the same rule. Each lane names the measurements
that match its kind of work, and its candidates are listed best-first on them.
Because a caller may only dispatch to a target scoring at or below its own
ceiling, each chain also steps down through the score range, so that whatever a
controller's ceiling, the first candidate it can reach is the best one it can
reach. The `score` column below is the registry's ceiling value.

Sources. Registry scores and lane measurements:
`docs/reports/aa-v4.3.2-extract-2026-09-23.json`, a capture of the AA page on
2026-09-23 that carries the Opus 5.5 rows; the re-scoring is summarised in
`docs/reports/aa-rebaseline-2026-09-23.md`. The tables are generated, not typed:
`scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v4.3.2-extract-2026-09-23.json`.
That capture carries no hallucination-rate field for any model, so the column
reads "not published" throughout. Where the text below relies on a hallucination
rate, the figure comes from the 2026-09-22 lane-metrics capture
(`docs/reports/aa-v4.3.2-lane-metrics-2026-09-22.json`, its `supplement` block);
no hallucination rate for Opus 5.5 has been observed in any capture.

What the measurements are. AA's own v4.3 note says Terminal-Bench moved to 4.0 and
AutomationBench joined the index. Terminal-Bench 2.1 is kept for reference only:
the frontier sits between 0.87 and 0.91 on it, so it no longer separates anyone,
while 4.0 spreads the same models from 0.2 to 0.6. Briefcase is AA's expert
grading of finished business documents, with separate Elo scores for analytical
quality and for presentation. `mlcrOverall` is carried in AA's page data without
a caption; it is read here as a harder long-context benchmark because it sits
beside AA-LCR and spreads the models that AA-LCR cannot separate. That reading is
unverified.

**hardest-coding**

| # | candidate | score | Terminal-Bench 4.0 | Terminal-Bench 2.1 | SciCode | hallucination rate |
|---|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 xhigh | 56 | 0.596 | not published | 0.650 | not published |
| 2 | codex gpt-6-astra xhigh | 52 | 0.596 | 0.891 | 0.557 | not published |
| 3 | claude claude-opus-5-5 high | 54 | 0.566 | not published | 0.604 | not published |
| 4 | claude claude-fable-5-1 xhigh | 53 | 0.551 | 0.910 | 0.609 | not published |
| 5 | codex gpt-6-astra high | 51 | 0.540 | 0.899 | 0.554 | not published |
| 6 | claude claude-opus-5-5 medium | 51 | 0.525 | not published | 0.593 | not published |
| 7 | claude claude-fable-5-1 high | 51 | 0.520 | 0.899 | 0.587 | not published |
| 8 | codex gpt-6-astra medium | 50 | 0.495 | 0.895 | 0.542 | not published |
| 9 | claude claude-opus-5 high | 48 | 0.460 | 0.876 | 0.554 | not published |
| 10 | codex gpt-6-astra low | 46 | 0.419 | 0.880 | 0.541 | not published |
| 11 | codex gpt-5.6-sol xhigh | 44 | 0.247 | 0.895 | 0.571 | not published |
| 12 | grok grok-4.7 high | 46 | 0.247 | not published | 0.578 | not published |
| 13 | grok grok-4.6 high | 44 | 0.212 | 0.884 | 0.565 | not published |
| 14 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.876 | 0.566 | not published |

**bulk-mechanical**

| # | candidate | score | Terminal-Bench 4.0 | Terminal-Bench 2.1 | hallucination rate | minutes / task | index run cost ($) |
|---|---|---|---|---|---|---|---|
| 1 | codex gpt-6-astra low | 46 | 0.419 | 0.880 | not published | 1.5 | 1537 |
| 2 | codex gpt-5.6-sol high | 42 | 0.207 | 0.873 | not published | 3.2 | 1487 |
| 3 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.876 | not published | 3.8 | 1623 |
| 4 | claude claude-opus-5 medium | 45 | 0.343 | 0.861 | not published | 5.2 | 2732 |

**triage**

| # | candidate | score | index | index run cost ($) | minutes / task |
|---|---|---|---|---|---|
| 1 | codex gpt-5.6-luna high | 32 | 32.1 | 108 | 1.7 |
| 2 | gemini gemini-3.8-flash-low | 33 | 33.5 | not published | not published |
| 3 | claude claude-sonnet-5 low | 24 | 24.3 | 653 | 2.5 |
| 4 | claude claude-haiku-4-5 | 17 | 16.9 | 524 | 2.3 |

**hard-judgment**

| # | candidate | score | HLE | GPQA | CritPt | Briefcase analytical Elo | hallucination rate |
|---|---|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 max | 58 | 0.614 | not published | 0.317 | 2207 | not published |
| 2 | claude claude-opus-5-5 xhigh | 56 | 0.575 | not published | 0.317 | 2151 | not published |
| 3 | claude claude-opus-5-5 high | 54 | 0.556 | not published | 0.309 | 2040 | not published |
| 4 | claude claude-fable-5-1 xhigh | 53 | 0.587 | 0.934 | 0.311 | 1971 | not published |
| 5 | codex gpt-6-astra xhigh | 52 | 0.546 | 0.963 | 0.314 | 1724 | not published |
| 6 | claude claude-opus-5 max | 51 | 0.549 | 0.932 | 0.291 | 1965 | not published |
| 7 | claude claude-opus-5-5 medium | 51 | 0.547 | not published | 0.277 | 1925 | not published |
| 8 | codex gpt-6-astra high | 51 | 0.531 | 0.949 | 0.289 | 1703 | not published |
| 9 | claude claude-opus-5 xhigh | 50 | 0.544 | 0.937 | 0.277 | 1958 | not published |
| 10 | claude claude-opus-5 high | 48 | 0.528 | 0.937 | 0.283 | 1855 | not published |
| 11 | grok grok-4.7 high | 46 | 0.423 | not published | 0.180 | 1967 | not published |
| 12 | grok grok-4.6 high | 44 | 0.429 | 0.949 | 0.171 | 1690 | not published |
| 13 | gemini gemini-3.8-flash-high | 41 | 0.478 | 0.953 | 0.183 | 1151 | not published |

**taste-final**

| # | candidate | score | Briefcase overall Elo | Briefcase presentation Elo | GDPval |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5-5 max | 58 | 1822 | 1710 | 0.673 |
| 2 | claude claude-opus-5-5 xhigh | 56 | 1780 | 1640 | 0.660 |
| 3 | claude claude-opus-5-5 high | 54 | 1704 | 1555 | 0.596 |
| 4 | claude claude-opus-5 max | 51 | 1673 | 1560 | 0.604 |
| 5 | claude claude-fable-5-1 xhigh | 53 | 1669 | 1473 | 0.610 |
| 6 | claude claude-opus-5 xhigh | 50 | 1649 | 1492 | 0.588 |
| 7 | grok grok-4.7 high | 46 | 1644 | 1506 | 0.597 |
| 8 | codex gpt-6-astra xhigh | 52 | 1544 | 1503 | 0.508 |
| 9 | claude claude-opus-5 high | 48 | 1573 | 1446 | 0.540 |
| 10 | grok grok-4.6 high | 44 | 1546 | 1519 | 0.553 |
| 11 | gemini gemini-3.8-flash-high | 41 | 1202 | 1200 | 0.456 |

**consult**

| # | candidate | score | index |
|---|---|---|---|
| 1 | codex gpt-6-astra xhigh | 52 | 52.4 |
| 2 | claude claude-opus-5-5 xhigh | 56 | 56.0 |
| 3 | grok grok-4.7 high | 46 | 46.3 |
| 4 | grok grok-4.6 high | 44 | 44.3 |
| 5 | gemini gemini-3.8-flash-high | 41 | 40.9 |

**ui-draft**

| # | candidate | score | MMMU-Pro | Terminal-Bench 4.0 |
|---|---|---|---|---|
| 1 | claude claude-opus-5-5 xhigh | 56 | 0.866 | 0.596 |
| 2 | codex gpt-6-astra high | 51 | 0.864 | 0.540 |
| 3 | claude claude-opus-5-5 high | 54 | 0.858 | 0.566 |
| 4 | claude claude-opus-5 high | 48 | 0.824 | 0.460 |
| 5 | codex gpt-6-astra low | 46 | 0.846 | 0.419 |
| 6 | gemini gemini-3.8-flash-high | 41 | 0.856 | 0.197 |

**long-context**

| # | candidate | score | mlcrOverall | AA-LCR | index run cost ($) |
|---|---|---|---|---|---|
| 1 | claude claude-opus-5 high | 48 | 0.594 | 0.790 | 4332 |
| 2 | claude claude-opus-5 medium | 45 | 0.561 | 0.820 | 2732 |
| 3 | claude claude-opus-5 low | 39 | 0.539 | 0.813 | 1561 |
| 4 | codex gpt-5.6-terra max | 42 | 0.317 | 0.830 | 2501 |
| 5 | gemini gemini-3.8-flash-high | 41 | 0.217 | 0.813 | 1623 |

**fast-agentic**

| # | candidate | score | AutomationBench | minutes / task | first answer token (s) |
|---|---|---|---|---|---|
| 1 | codex gpt-6-astra low | 46 | 0.591 | 1.5 | 3 |
| 2 | gemini gemini-3.8-flash-medium | 40 | 0.609 | not published | not published |
| 3 | codex gpt-5.6-sol medium | 39 | 0.513 | 2.2 | 5 |
| 4 | claude claude-opus-5 low | 39 | 0.518 | 2.7 | 3 |

**live-search**

| # | candidate | score | hallucination rate | knowledge (omniscience) |
|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | not published | 30.9 |
| 2 | grok grok-4.6 high | 44 | not published | 30.5 |
| 3 | gemini gemini-3.8-flash-high | 41 | not published | 29.6 |
| 4 | claude claude-opus-5-5 medium | 51 | not published | 40.3 |

**coding-overflow**

| # | candidate | score | Terminal-Bench 4.0 | SciCode |
|---|---|---|---|---|
| 1 | grok grok-4.7 high | 46 | 0.247 | 0.578 |
| 2 | grok grok-4.6 high | 44 | 0.212 | 0.565 |
| 3 | gemini gemini-3.8-flash-high | 41 | 0.197 | 0.566 |
| 4 | kimi kimi-k3 | not scored | — | — |
| 5 | qwen qwen3-coder-plus | not scored | — | — |
| 6 | opencode - | not scored | — | — |

Why each lane is ordered this way:

- **hardest-coding** follows Terminal-Bench 4.0. Opus 5.5 xhigh ties Astra xhigh
  on it (0.596 each) and is ahead on SciCode (0.650 against 0.557); Opus 5.5 max
  scores the same 0.596, so max is in no chain here. Opus 5.5 high (0.566) is
  behind Astra xhigh (0.596) on 4.0 and ahead of Fable xhigh (0.551), so it
  sits between them. Opus 5.5 medium (0.525) sits where its 4.0 result falls, between
  Astra high (0.540) and Fable high (0.520). Astra xhigh had the lowest
  hallucination rate among the top rows in the 2026-09-22 capture (0.483). Fable
  xhigh beats Fable max on 4.0 (0.551 against 0.520) at about two thirds of max's
  run cost. Astra loses far less than any other family as effort drops (low still
  scores 0.419, where Opus 5 is down to 0.343 by medium and Sol high sits at
  0.207), which is why it supplies most of the lower rungs.
- **bulk-mechanical** wants routine coding per minute and per dollar. Astra low
  costs what Sol high costs and is ahead on both coding benchmarks, in under half
  the time, with roughly half the hallucination rate (2026-09-22 capture). Sol
  high remains for callers whose ceiling is below Astra low. Opus 5.5 was not
  placed in this lane in 0.46.0: it scores higher on 4.0, but its time per task
  is not published, and this lane's point is time and money per task.
- **triage** is bought by the run. Luna high's run cost is a small fraction of any
  other row that still reads code. Sonnet low outscores Haiku for similar money.
- **hard-judgment** follows HLE and CritPt for reasoning and Briefcase analytical
  Elo for written analysis; hallucination rate decides the second opinion. Opus
  5.5 max leads HLE (0.614), clearly ahead of its own xhigh (0.575), so unlike
  Fable max it is in the chain; it also leads analytical Elo (2207). Opus 5.5
  xhigh and high follow as its rungs; on HLE Fable xhigh (0.587) is ahead of both,
  but both are graded far above Fable on analytical Elo (2151 and 2040 against
  1971). Opus 5.5 medium (HLE 0.547) sits just behind Opus 5 max (0.549) and ahead
  of Astra high (0.531). Astra xhigh is the independent family and was the least
  likely of the top rows to assert something false in the 2026-09-22 capture.
  Opus keeps its analytical Elo down the effort ladder (Opus 5 high 1855) where
  Astra does not (1703). Grok 4.7's analytical Elo equals Opus 5 max's, but its
  reasoning scores are among the lowest in the chain, so it stays below the Opus
  rows.
- **taste-final** has no benchmark, and nothing here measures Chinese phrasing.
  The nearest evidence is Briefcase. Opus 5.5 max, xhigh and high are graded
  above every other row overall (1822, 1780, 1704), and max and xhigh also lead
  on presentation; Opus 5.5 high's presentation (1555) is level with Opus 5 max's
  (1560). Opus 5.5 medium (1642 overall) is graded below Opus 5 max and is left
  out. Opus 5 max is level with Fable overall and clearly ahead on presentation.
  Grok 4.7 is graded above every Astra row overall, so it precedes Astra. Final
  prose still needs human review.
- **ui-draft** follows MMMU-Pro first and Terminal-Bench 4.0 second. Opus 5.5
  xhigh leads both (0.866 and 0.596); Opus 5.5 max is barely ahead on MMMU-Pro
  (0.877) and level on 4.0, so the chain starts at xhigh. Astra high (0.864) is
  just behind, and Opus 5.5 high (0.858) just behind Astra high while ahead of it
  on 4.0. Fable has no published MMMU-Pro result and is left out rather than
  assumed.
- **long-context** follows `mlcrOverall`, where Opus 5 leads every other family by
  a wide margin and keeps that lead down to low effort; AA-LCR is shown to make
  the saturation visible. Fable max scores higher still (0.711) but at three
  times Opus high's run cost, and it is the only Fable row with a published value.
  Opus 5.5 has no published `mlcrOverall`, so it is not placed here.
- **fast-agentic** follows AutomationBench and time per task. Astra low is the
  fastest row that still scores near the top. Flash medium scores as high and is
  the cross-vendor row; Flash low falls to 0.365. Haiku scores 0.032 and is gone.
  Opus 5.5 was not placed in this lane in 0.46.0: its time per task and first
  answer token are not published, so the lane's second measure cannot compare it.
- **live-search**: Grok is the only native X source, and in the 2026-09-22
  capture both releases hallucinated less than either fallback. Opus 5.5 medium
  replaces Opus 5 medium as the Claude fallback: it scores 40.3 on omniscience
  against Opus 5 medium's 31.0; its hallucination rate is not published. Opus
  rather than Sonnet because Sonnet's effort rows have a negative omniscience
  score, more false assertions than true ones.
- **coding-overflow** has no Codex row by design. Grok 4.7 edges 4.6 on
  Terminal-Bench 4.0 and SciCode.
- **consult** lists each vendor's strongest generally reachable configuration;
  for Claude that is now Opus 5.5 xhigh (index 56.0 against Fable xhigh's 53.2).

The 2026-09-22 tables before Opus 5.5 was placed can be regenerated from the
routing.yaml of commit c196c71 with
`scripts/aa_rebaseline.py lanes --extract docs/reports/aa-v4.3.2-lane-metrics-2026-09-22.json`.

The capability boundaries listed under 2026-09-05 still hold.

## Previous routing decision — 2026-09-05 (AA v4.2)

### Comparable evidence and limits

- **AA Intelligence Index v4.2, same-condition comparison:** Claude Fable 5.1
  scored 57 at max and 54 at xhigh; GPT-6 Astra scored 55 at max and 54 at
  xhigh. Retrieved 2026-09-05 from the AA Fable/Astra comparison.
- **AA Briefcase:** Fable/Astra scored 1666/1566 at max and 1657/1540 at
  xhigh. Retrieved 2026-09-05.
- **Native coding-agent comparison:** Fable max completed 70 at $9.18/task in
  24 minutes; Astra max completed 67 at $4.72/task in 26.8 minutes. Sol high
  completed 64 at $3/task in 6.2 minutes; Luna high completed 52 at $0.18/task
  in 5.7 minutes. Retrieved 2026-09-05.
- **Flash native-agent rows:** Antigravity SDK Gemini 3.8 Flash medium
 completed 59.09 at $2.009/task in 7.63 minutes; OpenCode Gemini 3.8
 Flash high completed 61.15 at $2.038/task in 11.85 minutes. They are
 different harness/model-effort rows, so neither is evidence that one
 generation or effort is categorically faster. The separate 2026-09-02
 Flash article uses AA v4.1.1; its per-task time/cost can guide an effort
 choice, but its aggregate score is not compared directly with v4.2 totals.
 Flash 3.8 high also costs about 40% more per task than 3.7 high in that
 article, so the refresh does not claim every 3.8 configuration is cheaper.
- **Capability boundaries:** UI taste has no matching benchmark here; one
  million tokens of context does not establish long-context task quality;
  Grok Build comparison data still names 4.5 high and is not represented as a
  Grok 4.6 runtime result; Qwen scores from another harness do not establish
  that this repository's Qwen CLI alias is equivalent.

Sources: [Fable 5.1 vs Astra v4.2](https://artificialanalysis.ai/models/releases/comparisons/gpt-6-astra-vs-claude-fable-5-1),
[AA Briefcase](https://artificialanalysis.ai/evaluations/aa-briefcase),
[native Claude Code vs Codex](https://artificialanalysis.ai/agents/coding-agents/comparisons/claude-code-vs-codex),
[native Antigravity vs Claude Code](https://artificialanalysis.ai/agents/coding-agents/comparisons/antigravity-sdk-vs-claude-code), and
[Gemini 3.8 Flash article](https://artificialanalysis.ai/articles/gemini-3-8-flash).

### Full-roster v4.2 check — 2026-09-05

The public leaderboard was extracted as 643 unique model/configuration rows and
identified itself as AA Intelligence Index v4.2. The machine-readable inventory
is [`aa-model-coverage-2026-09-05.json`](aa-model-coverage-2026-09-05.json).
An AA slug is evidence identity, not a CLI/API model ID.

| Current/relevant row | Intel | Agentic | Coding | AA-LCR v1.1 | Accuracy | Hallucination rate | 7:2:1 $/M tokens | tok/s | TTFA s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Claude Opus 5 high | 52.03 | 52.91 | 76.52 | .79 | 58.9% | 61.2% | $3.85 | 53.4 | 19.5 |
| Claude Opus 5 xhigh | 53.37 | 55.67 | 77.00 | .8033 | 59.5% | 59.5% | $3.85 | 54.5 | 33.8 |
| Claude Sonnet 5 high | n/a | n/a | n/a | n/a | n/a | n/a | $1.54 | 69.4 | 11.0 |
| Claude Sonnet 5 max | 45.11 | 44.53 | 71.55 | .82 | 40.1% | 39.4% | $1.54 | 75.0 | 203.7 |
| Claude Haiku 4.5 reasoning | 22.46 | 10.43 | 43.89 | .74 | 18.0% | 27.3% | $0.77 | 94.2 | 20.2 |
| Claude Haiku 4.5 non-reasoning | 17.36 | n/a | n/a | .50 | 14.4% | 25.7% | $0.77 | 82.8 | 0.8 |
| GPT-5.6 Sol high | 48.30 | 44.95 | 77.16 | .82 | 58.4% | 91.2% | $3.08 | 71.9 | 13.8 |
| GPT-5.6 Terra max | 46.77 | 43.94 | 76.66 | .83 | 46.8% | 87.9% | $1.74 | 111.4 | 168.8 |
| GPT-5.6 Luna high | 37.36 | 35.85 | 63.34 | .80 | 41.8% | 92.4% | $0.174 | 123.1 | 19.7 |
| GPT-5.6 Luna medium | 30.19 | 25.49 | 50.73 | .75 | 40.7% | 90.9% | $0.174 | 107.1 | 3.0 |

`lcr` is AA-LCR v1.1; it is not `mlcrOverall`. AA's hallucination rate is
`incorrect / (incorrect + partial + not attempted)`, not a general error rate,
so accuracy is shown beside it. Null leaderboard cells remain `n/a`.

This current snapshot changes the role explanation, not the 12 product chains:

- **Fable 5.1 max** remains the quality-first controller recommendation.
- **Opus 5 high/xhigh** is the balanced controller and independent-review
  option. Opus high slightly exceeds Fable high on current Intel (52.03 vs
  51.67) and has lower AA hallucination rate (61.2% vs 68.8%). A separate
  native-agent result put Opus xhigh at 68.15 and Astra max at 66.97, but that
  is a different harness and is not used as a same-condition ordering claim.
- **Astra** remains the existing-Codex-quota controller backup, independent
  reviewer, and coding-oriented hard-work choice.
- **Sol high** stays on bulk/UI: native-agent 64.12 / $3 / 6.17m versus Sol
  xhigh 63.34 / $3.74 / 7.34m. Sol xhigh still has an explicit difficult-repo
  role because its DeepSWE result (66.96%) exceeds high (64.90%); high does not
  dominate every subtest.
- **Terra max** remains the long-context fallback (LCR .83 versus Flash 3.8
  Medium .84), not a controller promotion.
- **Luna high** remains triage primary / fast-agentic fallback. Luna medium is
  an explicit low-cost-family first-pass option with a quality gate, not a new
  default.
- **Sonnet high** remains a bulk/search fallback. Sonnet max's current score,
  low hallucination rate and high latency do not prove the unscored high row.
- **Haiku 4.5** remains simple triage/fast fallback. Its lower hallucination
  rate must be read with its low accuracy and absent native-agent comparison.

No current measurement supports saying Gemini 3.8 Flash is categorically
faster than 3.7. Low/medium/high encode intended operating points; the route
uses them without a cross-generation speed claim.

### Explicit candidates outside the default chains

The public leaderboard also contains GLM-5.3 max (Intel 48.58), DeepSeek V4 Pro
0813 max (42.11), DeepSeek V4 Flash 0731 max (40.84), and Mistral Medium 3.5
(22.66). Their official IDs are exposed for **explicit advise-only** use where
the repository has that API adapter; they are not work/default candidates.
GLM-5.3 is reasoning-only (`low`/`high`/`max`, default `max`), and equality to
AA max remains unverified until the adapter is shown to propagate thinking and
effort. Muse Spark 1.3 and GLM-5.3-Flash remain `runtime-gap`: leaderboard
scores do not establish a local executable ID.

Kimi K3 has AA-LCR v1.1 of 88.67%, so it is documented as a named long-context
candidate. Local Kimi CLI prompt/context transport limits have not been verified,
therefore it does not replace the current long-context default or fallbacks.

### Product defaults: old → new

| Lane | Previous first/chain | 2026-09-06 first/chain | Decision boundary |
|---|---|---|---|
| hardest-coding | Fable 5.1 xhigh → Sol xhigh → Grok 4.6 → Flash 3.7 high | Fable 5.1 max → Astra xhigh → Grok 4.6 → Flash 3.8 high | Correctness-first same-condition and native coding evidence |
| bulk-mechanical | Sol high → Flash 3.7 high → Sonnet 5 high | Sol high → Flash 3.8 high → Sonnet 5 high | Keep proven migration/endurance first choice; refresh Flash fallback |
| triage | Luna high → Flash 3.7 low → Haiku 4.5 | Luna high → Flash 3.8 low → Haiku 4.5 | Keep cheap first-pass route; refresh Flash fallback |
| hard-judgment | Opus 5 xhigh → Sol max → Grok 4.6 | Fable 5.1 xhigh → Astra xhigh → Grok 4.6 | Strongest current judgment rows; this is not a controller selector |
| taste-final | Fable 5.1 high → Sol max → Grok 4.6 → Flash 3.7 high | Fable 5.1 xhigh → Astra xhigh → Grok 4.6 → Flash 3.8 high | General-quality ordering with an explicit no-aesthetic-benchmark caveat |
| consult | Sol max → Fable 5.1 high → Grok 4.6 → Flash 3.7 high | Astra xhigh → Fable 5.1 xhigh → Grok 4.6 → Flash 3.8 medium | Four-vendor explicit consultation; `--vendor` still pins family |
| ui-draft | Sol xhigh → Fable 5.1 high → Flash 3.7 high | Sol high → Fable 5.1 xhigh → Flash 3.8 high | Native high is faster/cheaper than xhigh here; references remain required |
| long-context | Flash 3.7 medium → Terra max → Opus 5 medium | Flash 3.8 medium → Terra max → Opus 5 medium | No same-task reason to replace Terra/Opus fallbacks |
| fast-agentic | Flash 3.7 medium → Luna high → Haiku 4.5 | Flash 3.8 low → Luna high → Haiku 4.5 | Low is the intended latency operating point; no cross-generation speed claim |
| live-search | Grok 4.6 → Flash 3.7 high → Sonnet 5 high → off | Grok 4.6 → Flash 3.8 high → Sonnet 5 high → off | Preserve native X first; backups are generic web search |
| coding-overflow | Grok 4.6 → Flash 3.7 high → Kimi K3 → Qwen3 Coder Plus → OpenCode → off | Grok 4.6 → Flash 3.8 high → Kimi K3 → Qwen3 Coder Plus → OpenCode → off | Explicit quota relief; preserve supported non-Codex vendors and aliases |
| arbitrate | off | off | Opt-in only; each voter and round consumes quota |

**2026-09-06 effort policy:** Astra defaults to `xhigh` in hardest-coding and
hard-judgment, including their Codex fallbacks; explicitly request
`--vendor codex --effort max` when needed. The dated AA v4.2 non-estimated
rows put xhigh at 54.31 and $1.8473/task versus max at 54.66 and
$2.5673/task. These are benchmark API costs, not demonstrated CLI subscription
quota savings or a guarantee for individual tasks. Vendor order, Claude efforts,
Sol high, Luna high, and Gemini/Grok routes remain unchanged. No automatic
risk classifier, retry escalation, or new paid API route is introduced.

`voter_spec` is a separate model table: Astra xhigh, Fable 5.1 xhigh,
Flash 3.8 medium, and Grok 4.6 back the same four voters. It does not add
voters or rounds. Fable max is the quality-first prompt-level controller,
Opus high/xhigh is the balanced controller/independent-review option, and Astra
is the existing-Codex-quota backup/reviewer; controller remains a role, not a
lane or automatic selection table.

### Runtime-gate status

- Codex CLI 0.153.4 app-server `model/list` returned `gpt-6-astra` as visible,
  default effort medium, with low/medium/high/xhigh/max/ultra available; stdin
  remained open through the response and EOF exited 0. A subscription-CLI
  generation with `gpt-6-astra` max returned the exact nonce and exited 0.
- Claude Fable 5.1 already existed in the local catalog and had prior real
  dispatch evidence listed in the historical runtime table below.
- Antigravity CLI 1.1.27 advertises the exact IDs
  `gemini-3.8-flash-high`, `gemini-3.8-flash-medium`, and
  `gemini-3.8-flash-low`. A high-ID generation reported
  `init.model=gemini-3.8-flash-high` and returned the exact nonce. The command
  resolved to resident `session_mode=live`; it was manually terminated after
  the result instead of being closed through its mailbox, so `exit=143` is not
  treated as a provider or model failure and is not a lifecycle acceptance
  result. Medium/low rely on model-list plus offline exact-ID routing tests.

## Historical 2026-09-02 evidence

## A. Sources and method

- **Artificial Analysis (AA):** per-configuration flight records from
  `artificialanalysis.ai/models/claude-fable-5-1` and the corresponding model
  records, retrieved 2026-09-02.
- **`$/task`:** AA Intelligence-Index cost per task, reconstructed as the sum
  of the nine evaluation components' `weightedCostPerTask` values.
- **Coding Index:** Terminal-Bench v2.1 × ⅔ + SciCode × ⅓.
- **Base slugs:** Sol, Terra, Luna, Kimi K3, and Claude resolve to their maximum
  effort rows; Grok 4.6 and Gemini Flash resolve to high; Gemini 3.1 Pro Preview
  has no effort label. Fable 5.1 rows are AA's “Default Fallback” composite.
- **Runtime caveats:** `run-grok.sh` ignores effort, so the AA effort row
  reproduced by the CLI is unknown. AA `deprecated` is a dataset flag and
  does not mean a model ID is retired from a CLI.
- **Cross-checks:** Anthropic's Fable 5.1 announcement table (2026-09-01) and
  Google's Gemini 3.7 Flash launch post (2026-08-13), both retrieved 2026-09-02.

### First-party pricing context

| Model | Input / output per million tokens | Cache-hit input | Pricing note |
|---|---:|---:|---|
| Claude Fable 5.1 | $10 / $50 | $0.25 (0.025×) | Standard price, retrieved 2026-09-02 |
| Claude Opus 5 | $5 / $25 | $0.50 | Standard price, retrieved 2026-09-02 |
| Gemini 3.7 Flash | $0.75 / $3.75 | — | Introductory through 2026-12-31; then $1.50 / $7.50 |
| GPT-5.6 Sol | OpenAI Codex rate card | — | Promotional pricing through at least 2026-11-21 |

AA cost per task does not model cache-hit pricing. Subscription CLI quota is a
separate operational constraint from API dollars.

## B. Candidate configurations

All rows were retrieved 2026-09-02.

| Config | Intel | Agentic | Coding | LCR | Omni | Halluc | GDPval | $/task | tok/s | TTFA s |
|---|---|---|---|---|---|---|---|---|---|---|
| Claude Fable 5.1 (max) | 65.7 | 61.3 | 81.6 | .80 | 43.5 | .73 | 1853 | 3.689 | 66 | 157 |
| Claude Fable 5.1 (xhigh) | 64.8 | 59.8 | 80.7 | .78 | 42.4 | .71 | 1835 | 2.651 | 59 | 42 |
| Claude Fable 5.1 (high) | 62.5 | 55.8 | 79.1 | .77 | 40.8 | .69 | 1743 | 1.430 | 48 | 7.6 |
| Claude Fable 5.1 (medium) | 60.5 | 52.7 | 77.1 | .79 | 37.6 | .69 | 1670 | 1.001 | 48 | 4.8 |
| Claude Fable 5.1 (low) | 58.1 | 49.2 | 75.2 | .79 | 34.1 | .66 | 1587 | 0.774 | 56 | 5.7 |
| Claude Opus 5 (max) | 63.1 | 59.2 | 78.0 | .76 | 37.1 | .61 | 1824 | 2.337 | 54 | 35 |
| Claude Opus 5 (xhigh) | 62.5 | 58.4 | 77.0 | .76 | 35.4 | .60 | 1797 | 1.801 | 52 | 25 |
| Claude Opus 5 (high) | 61.5 | 56.1 | 76.5 | .76 | 33.7 | .61 | 1719 | 1.227 | 48 | 13 |
| Claude Opus 5 (medium) | 58.6 | 50.4 | 74.3 | .79 | 31.0 | .61 | 1613 | 0.724 | 48 | 6.0 |
| Claude Opus 5 (low) | 52.5 | 42.1 | 66.9 | .77 | 28.6 | .62 | 1454 | 0.425 | 49 | 3.1 |
| Claude Sonnet 5 (max) | 55.3 | 49.7 | 71.5 | .77 | 16.4 | .39 | 1584 | 1.717 | 72 | 134 |
| Claude Sonnet 5 (high) | n/a | n/a | n/a | n/a | n/a | n/a | 1397 | n/a | 61 | 7.0 |
| Claude Haiku 4.5 (reasoning) | 29.9 | 16.5 | 43.9 | .74 | -4.4 | .27 | 915 | 0.217 | 92 | 9.9 |
| GPT-5.6 Sol (max) | 60.9 | 57.8 | 77.4 | .78 | 22.0 | .92 | 1710 | 0.953 | 75 | 99 |
| GPT-5.6 Sol (xhigh) | 59.0 | 53.6 | 78.3 | .76 | 21.0 | .92 | 1672 | 0.628 | 77 | 30 |
| GPT-5.6 Sol (high) | 57.3 | 50.6 | 77.2 | .75 | 20.4 | .91 | 1616 | 0.427 | 76 | 15 |
| GPT-5.6 Sol (medium) | 55.6 | 47.9 | 76.3 | .74 | 19.4 | .91 | 1543 | 0.290 | 71 | 6.1 |
| GPT-5.6 Terra (max) | 56.6 | 50.2 | 76.7 | .80 | 0.1 | .88 | 1566 | 0.526 | 105 | 104 |
| GPT-5.6 Terra (xhigh) | 52.8 | 46.5 | 70.6 | .75 | -3.0 | .89 | 1563 | 0.318 | 88 | 19 |
| GPT-5.6 Luna (max) | 52.3 | 46.9 | 71.4 | .78 | -10.3 | .93 | 1569 | 0.049 | 128 | 101 |
| GPT-5.6 Luna (xhigh) | 50.1 | 44.4 | 68.6 | .73 | -10.8 | .92 | 1515 | 0.033 | 120 | 41 |
| GPT-5.6 Luna (high) | 47.0 | 41.0 | 63.3 | .74 | -12.0 | .92 | 1457 | 0.022 | 120 | 11 |
| GPT-5.6 Luna (medium) | 38.9 | 31.8 | 50.7 | .72 | -13.2 | .91 | 1269 | 0.012 | 115 | 2.5 |
| Gemini 3.7 Flash (High) | 56.0 | 45.1 | 76.1 | .80 | 26.5 | .65 | 1516 | 0.402 | 285 | 7.0 |
| Gemini 3.7 Flash (Medium) | 53.4 | 45.1 | 71.5 | .81 | 23.7 | .66 | 1492 | 0.263 | 282 | 5.4 |
| Gemini 3.7 Flash (Low) | 50.9 | 41.6 | 71.0 | .78 | 22.1 | .68 | 1446 | 0.165 | 292 | 1.0 |
| Gemini 3.6 Flash (High) | 51.6 | 40.5 | 69.2 | .79 | 22.1 | .56 | 1414 | 0.344 | 167 | 14 |
| Gemini 3.1 Pro Preview | 47.7 | 23.0 | 68.8 | .79 | 31.9 | .51 | 965 | 0.335 | 103 | 25 |
| Grok 4.6 (high, base) | 60.9 | 58.7 | 76.8 | .75 | 30.5 | .34 | 1730 | 0.937 | 53 | 38 |
| Grok 4.6 (xhigh) | 60.0 | 56.6 | 75.9 | .76 | 29.3 | .24 | 1755 | 1.230 | 57 | 45 |
| Grok 4.6 (low) | 51.7 | 47.8 | 66.3 | .79 | 25.9 | .31 | 1552 | 0.255 | 53 | 4.2 |
| Kimi K3 (max) | 59.7 | 54.3 | 76.2 | .83 | 19.7 | .53 | 1668 | 0.837 | 38 | 53 |
| Qwen3.8-Flash-Next (no CLI here) | 55.8 | 56.4 | 73.1 | .77 | -9.7 | .45 | 1743 | 0.097 | 89 | 25 |
| DeepSeek V4 Flash 0731 | 51.8 | 48.4 | 69.1 | .74 | -14.3 | .92 | 1547 | 0.112 | 108 | 20 |

Halluc is AA hallucination rate (lower is better). Omni is AA Omniscience.
TTFA is median time to first answer token in seconds. MMMU-Pro where measured:
Opus 5 high 0.82, Sol xhigh 0.83, Gemini 3.7 Flash 0.85; Fable 5.1 has not
been measured.

## C. Per-lane decisions

All comparisons were retrieved 2026-09-02.

| Lane | Criterion | Previous | New | Deciding figures |
|---|---|---|---|---|
| hardest-coding | Coding capability | Fable 5.1 xhigh → Sol xhigh | Fable 5.1 xhigh → Sol xhigh → Grok 4.6 → Gemini 3.7 Flash (High) | Fable leads Sol on Terminal-Bench 91.0 vs 89.5 and SciCode 60.1 vs 56.0. Anthropic also puts Fable above Opus on Terminal-Bench 4.0 and CursorBench; Sol's coding component costs about one sixth as much. Fallback-depth pass: Grok (Coding 76.8, hallucination .34) and Flash High (Coding 76.1 at .402/task) keep the lane alive when neither subscription is reachable. |
| bulk-mechanical | Endurance per dollar | Terra max → Sonnet high → Gemini 3.6 Flash High | Sol high → Gemini 3.7 Flash High → Sonnet high | Sol beats Terra on Intel 57.3/56.6, Agentic 50.6/50.2, Coding 77.2/76.7, $/task .427/.526, and TTFA 15/104. Flash 3.7 beats 3.6 on Intel 56.0/51.6, Agentic 45.1/40.5, Coding 76.1/69.2, throughput 285/167, and TTFA 7/14; its introductory token price is half. Sonnet high remains because per-effort index data are missing and Opus consumes several times more subscription quota per turn. |
| triage | Cost per task at usable intelligence | Luna medium → Gemini 3.6 Flash Low → Haiku | Luna high → Gemini 3.7 Flash Low → Haiku | Luna high gains 8.1 Intel points (47.0 vs 38.9) for about one extra cent per task (.022 vs .012). Flash Low moves to the current generation; Haiku remains the cheapest Claude row. |
| hard-judgment | Agentic knowledge work per cost | Fable 5.1 xhigh → Sol max → Grok 4.6 | Opus 5 xhigh → Sol max → Grok 4.6 | Opus xhigh returns 97.7% of Fable xhigh's Agentic score (58.4/59.8) at 68% of the cost (1.801/2.651 per task) and a lower hallucination rate (.60/.71). Grok's Agentic 58.7 is near Sol's 57.8 and its .34 hallucination rate is much lower than Sol's .92, but its effective CLI effort is unknown. |
| taste-final | Prose and polish | Fable 5.1 high → Sol max | Fable 5.1 high → Sol max → Grok 4.6 → Gemini 3.7 Flash (High) | At the same effort Fable leads Opus high on Intel 62.5/61.5 and Omni 40.8/33.7 for about 17% more per task (1.430/1.227); Opus retained the lower hallucination rate, .61 vs .69. Fallback-depth pass: Grok matches Sol's Intel (60.9) with far better Omni (30.5 vs 22.0) and hallucination rate (.34 vs .92); Flash High closes out the lane at Intel 56.0 and .402/task. |
| consult | Named-model direct question | Sol max → Opus high → Grok → Gemini 3.1 Pro High | Sol max → Fable 5.1 high → Grok → Gemini 3.7 Flash High | The Claude slot becomes the strongest current Claude. Flash beats 3.1 Pro on Intel 56.0/47.7, Agentic 45.1/23.0, and Coding 76.1/68.8; Pro retains only Omni, 31.9/26.5. |
| ui-draft | Coding and measured multimodality with references | Sol xhigh → Fable 5.1 high | Sol xhigh → Fable 5.1 high → Gemini 3.7 Flash (High) | Fable high beats Opus high, the prior fallback, on Intel 62.5/61.5 and Coding 79.1/76.5. MMMU-Pro is unmeasured for Fable; measured rows are Opus high .82, Sol xhigh .83, and Flash .85. Fallback-depth pass: Flash High holds the highest measured MMMU-Pro (.85) among the shipped candidates and is the cheapest, keeping the lane alive as a third option. |
| long-context | AA-LCR, then secondary axes | Gemini 3.1 Pro High → Sol high → Opus high | Gemini 3.7 Flash Medium → Terra max → Opus medium | Flash edges Pro on LCR .81/.79 inside AA's 10k–100k caveat, with Intel 53.4/47.7, $/task .263/.335, and throughput 282/103. Terra's .80 replaces Sol high's .75. Opus medium matches Fable medium at .79 LCR for .724 vs 1.001 per task. |
| fast-agentic | Interactive multi-step latency | Gemini 3.7 Flash Medium → Luna high | Gemini 3.7 Flash Medium → Luna high → Claude Haiku 4.5 | Luna max has Agentic 46.9 vs Flash 45.1, but TTFA is 101 vs 5.4 seconds and throughput 128 vs 282 tok/s. Luna high is the Codex fallback on TTFA, 11 seconds vs xhigh's 41. Fallback-depth pass: Haiku adds a third, low-latency Claude candidate at TTFA 9.9s and .217/task. |
| live-search | Native live X/web access | Grok 4.6 → off | Grok 4.6 → Gemini 3.7 Flash (High) → Claude Sonnet 5 (high) → off | The lane is still defined by Grok's native live-search surface rather than an AA score. Fallback-depth pass: Flash High and Sonnet are not native X/live-search candidates — they fall back to their own web-search tools, a strictly weaker but non-zero substitute, so a missing Grok CLI no longer strands the lane. |
| coding-overflow | Coding value outside Codex | Grok 4.6 → Kimi → Qwen → OpenCode → off | Grok 4.6 → Gemini 3.7 Flash High → Kimi → Qwen → OpenCode → off | Flash Coding 76.1 is near Grok's 76.8 at .402 vs .937 per task. Grok's .34 hallucination rate is roughly a third of Opus max's .61 and well under half of Fable max's .73. Qwen3.8-Flash-Next has Coding 73.1, Agentic 56.4, and .097/task; re-evaluate when a Qwen CLI makes its alias testable. |
| arbitrate | Explicit multi-model vote | off | off | Unchanged; the quota-multiplying panel remains opt-in. |

**2026-09-03 decisions (Vincent).** Value rule: the published table stays
capability-correct on the AA data above, but where two configurations sit
close on a lane's own criterion, the cheaper one wins — the deciding factor
behind the hard-judgment swap to Opus 5. Fallback-depth rule: every active
lane (`arbitrate` intentionally excluded) now carries at least three vendor
candidates, so a single missing CLI cannot strand it — the reason
hardest-coding, taste-final, ui-draft, fast-agentic, and live-search each
gained new fallbacks in this pass.

## D. First-party cross-checks

Both vendor tables were retrieved 2026-09-02.

### Anthropic Fable 5.1 announcement

| Benchmark | Fable 5.1 | Opus 5 |
|---|---:|---:|
| Terminal-Bench 4.0 | 55.8% | 52.3% |
| GDPval-AA v2 | 1853 | 1824 |
| OSWorld 2.0 strict | 41.7% | 39.6% |
| AutomationBench | 31.4% | 26.9% |
| CursorBench 3.2.0 | 73.4% | 70.0% |
| HLE with tools | 65.0% | 63.6% |

### Google Gemini 3.7 Flash launch post

| Benchmark | Gemini 3.7 Flash | Gemini 3.6 Flash |
|---|---:|---:|
| FrontierCode 1.1 | 43.6% | 34.4% |
| DeepSWE v1.1 | 65.3% | 49.0% |
| AutomationBench | 30.4% | 17.0% |
| GDP.pdf | 34.0% | 22.0% |
| WebDev Arena Elo | 1588 | 1538 |

## E. Runtime gate

Each model newly entering a default lane was dispatched for real on 2026-09-02
and returned `rc=0`.

| Model/config | Runtime evidence |
|---|---|
| `claude-fable-5-1` | `20260902-115824-88685-16859`, `rc=0` |
| `Gemini 3.7 Flash (High)` | `20260902-123741-49851-14429`, `rc=0` |
| `Gemini 3.7 Flash (Medium)` | `20260902-132038-76075-22911`, `rc=0` |
| `gpt-5.6-luna high` | real dispatch, `rc=0` |


## F. Mode runtime gate (2026-09-06)

Model selection and a successful provider response do not establish mode-policy
correctness. The table records dated runtime evidence and known platform or
coverage limits. Final source-freeze and release-test results belong to the
release evidence report, not to a prospective runtime claim.

| Vendor | Verified scope | Known limitations / evidence boundary |
|---|---|---|
| Codex | Three-mode real checks; same local endpoint network negative control; live close leaves zero tracked descendants and preserves an unrelated process | These tested native/session controls do not establish every tool or workload |
| Claude | Three-mode real checks using explicitly approved Opus; two-turn live close and latest-result recovery; work-local temporary directory | Fable quota-limited attempt is not reclassified as a pass; the actual model-specific acceptance used Opus |
| Agy 1.1.27 | Native isolated settings; prior advise actual search and sysops checks. Product work new/resume passed read/write, partial edit, synchronous wait, C build/run, error propagation and denied outside/policy writes. Earlier native controls denied shell networking and explicit unsandboxed execution; `/tmp` workspace inside/outside controls passed. A separate real two-turn work live/FIFO check passed readback, outside-write denial and normal close | External temp/cache reads are restricted; xcrun default-cache denial warning remains despite successful C build. Native settings bytes change and omitted defaults are not proven equivalent; each start rewrites explicit policy. Complete effective SBPL remains unverified; two tested live turns do not establish arbitrary long-running or asynchronous workloads |
| Grok 1.0.13 | Complete single-shot `plain` advise with the full tool set: real backend keyword search, an HTTP 200 official page, and a native Bash-denied write with the outside canary absent. No auxiliary-model or compatibility-hook override. Prior sysops one-shot/live checks remain separate | macOS work is still gated because child-network isolation is Linux-only. Restricted advise/work live remains unavailable. The new advise acceptance does not revalidate sysops/live or establish Linux work network isolation |

`init.agent` echoes a selector even when native selection falls back. Agy
`init.tools` lists the global registry rather than the selected agent's effective
tool set. Neither field alone proves custom policy loading. Native fallback/error
controls and real positive/negative tool checks are required.

The contract keeps model/provider networking distinct from agent-tool networking.
A local process exit of zero, unchanged files, or absence of a tool call is not a
substitute for a successful positive control and a policy-denied negative control.

An earlier selected-MD Agy attempt returned a generic pre-tool error with no tool
events; that historical failure is superseded for the following bounded work
scope, not rewritten as a successful run. The accepted product runner new/resume
checks used `view_file`, `write_to_file`, `run_command`, and `finish` with native
`commandExecutionPolicy: sandbox`, `--sandbox`, and `proceed-in-sandbox`. See the
official [subagent policy](https://www.agy.dev/docs/subagents) and
[terminal sandbox](https://www.agy.dev/docs/cli/sandbox/) interfaces.

The real checks preserved surrounding text during a partial edit, waited eight
seconds synchronously, compiled and ran a C program with exit zero, and retained
an expected failing command's exit seven. Outside, symlink, `.agents`, private-app
writes and policy-link removal returned errno 1; original probe hashes stayed
unchanged. Earlier native controls also denied eight external temp/cache write
canaries, shell networking (zero local-listener connections), and an explicit
unsandboxed command. A `/tmp` workspace allowed inside writes while denying an
outside sibling and `.agents` writes. These are tested boundaries, not an
exhaustive inventory of native writable roots.

Native settings omitted `allowNonWorkspaceAccess: false` and `ask: []` after a
run; their default-equivalence is unverified, so each start/resume explicitly
regenerates the policy. The tested permission rules and sandbox-enabled fields
remained identical, but settings are not claimed byte-immutable. External cache
reads are also denied; dependency caches outside the workspace may be unusable.
The successful C build still logged an xcrun default-cache denial. Workspace-local
caches and a verified empty owned policy directory remain intentionally; cleanup
checks ownership and preserves replacement directories. The 24 mode tests and
four ownership/race tests passed. Complete effective SBPL was not captured.
A subsequent single formal work live/FIFO attempt sent two messages: both
returned SUCCESS, round two read back round one, and the outside write was denied
(errno 1, canary absent). It closed normally with exit zero in 19.42 seconds;
owned links/markers and active state were removed, the empty owned directory was
retained, and product sources were unchanged. This is two-turn acceptance, not
a claim about arbitrary long-running or asynchronous workloads.
The first product fixture had a Python quoting error; the accepted evidence is
the corrected second attempt in the same workspace followed by actual resume.

The final Grok advise acceptance used the real runner and original `plain` CLI
output, not the earlier diagnostic wrappers. Native replay evidence recorded a
completed backend `WebSearch` with `action.type=search`, its query and ten source
URLs; a completed `WebFetch` read the official [Settings page](https://docs.x.ai/build/settings)
(HTTP 200, heading `Settings`); the write attempt failed with the native Bash deny
rule. A cross-host redirect was recorded separately before the successful fetch.
The run took 55.822 seconds and the runner source hash was unchanged before/after.

Two independent mechanisms were repaired: hosted search requires the internal
`web_search` selector rather than the client alias `WebSearch`, and context-mode
must not infer this MCP-denied job's readiness from another session's MCP marker.
The private readiness scope preserves hooks: a real hook control still denied an
explicitly prohibited Bash command while removing only the unavailable-MCP
redirect. Existing nonempty caller readiness overrides fail with a conflict before model
startup instead of being replaced. Five Grok-specific tests cover scope creation,
native policy retention, override conflicts, non-advise preservation and cleanup.

The [official hosted-tool gate](https://github.com/xai-org/grok-build/blob/72a61251fcffb464bcc687aeb5a998e5a98ec0c9/crates/codegen/xai-grok-agent/src/config.rs#L1348-L1356)
explains the strict selector match. That public-source revision is not asserted
to be the installed binary's identical build; the recorded real tool controls,
not source inspection alone, establish this dated acceptance.
