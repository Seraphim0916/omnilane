## Reference

### Model aliases

目前的已核准快照 `aa-v5.0.2-2026-12-13-v1`：93 列實測、27 列推導分數、70 個別名、5 列比較資料；`approval.status` 為 `approved`。新增 **GPT-6.3 Astra**（`gpt-6.3-astra`：max 64、xhigh 62、high 61、medium 57、low 43；persistent 63 無一般推理強度選擇器，僅列 `reference_configs` 比較）：用途排序車道 `consult` 的 Codex 代表升為 `codex gpt-6.3-astra xhigh` 與 `high`，價值車道因 AA v5.0.2 尚未公佈 GPT-6.3 Astra 之 Terminal-Bench 4.0、HLE、Briefcase 分項與 mlcrOverall 而維持首選不變，四個非 max 檔位併入備援鏈並同步納入 `subscription-tiers.json`、`configure.sh` 與 `transport-compatibility.json`。Neon XHigh 與 Hydrogen XHigh 僅保留比較，不進派工、別名或傳輸探測。五列 Mythos 5.2 分數逐檔比照 Fable 5.2，來源見 `docs/reports/claude-mythos-5-2-scores.md`。

Previous approved snapshot `aa-v5.0.1-2026-11-18-v1` (2026-11-18, 86 measured rows plus 22 derived explicit-only bounds; see `docs/reports/aa-rebaseline-2026-11-18.md`):

- Adds **GPT-6.2 Astra** (`gpt-6.2-astra`: max 62, xhigh 62, high 60, medium 57, low 46) and **GPT-6.2 Sol** (`gpt-6.2-sol`: max 57, xhigh 56, high 55, medium 53, low 41). `aa_rebaseline.py value` moves `hardest-coding` and `long-context` heads to `codex gpt-6.2-astra xhigh` and `bulk-mechanical`'s head to `codex gpt-6.2-sol medium`, while `consult` upgrades its Codex lead to `codex gpt-6.2-astra xhigh` (followed by `high` and `gpt-6-astra xhigh`). Existing 76 measured rows and 22 derived bounds are unchanged; hosts must run `omnilane resign`.

Previous approved snapshot `aa-v5.0.1-2026-11-17-v1` (2026-11-17, approved by the operator on 2026-11-17; 76 measured rows plus 22 derived explicit-only bounds; see `docs/reports/aa-rebaseline-2026-11-17.md`):

- Scores `gemini/gemini-4-argon-medium` (`gemini-4-argon-medium`) at 48 (`score_raw` 47.60), replacing its conservative 50 bound and tightening `gemini-4-argon-low`'s explicit-only upper bound to 48; `aa_rebaseline.py value` places `gemini-4-argon-medium` at #2 in `ui-draft` and `hardest-coding` places it right after `gemini-4-hydrogen-high` in the Gemini tail (gated on host transport proof like Carbon and Hydrogen). Refreshes Carbon and Argon's `$2/$10` API pricing and Hydrogen xhigh's `mlcrOverall` (`0.211`).

Previous approved snapshot `aa-v5.0.1-2026-11-13-v2` (2026-11-13, approved by the operator on 2026-11-14; 75 measured rows plus 23 derived explicit-only bounds; see `docs/reports/aa-rebaseline-2026-11-13-v2.md`):

- Explicit only: `--vendor gemini --model gemini-pro-orchestrator-g1-pro` uses proxy ceiling 54 (not AA measured); unscored lower efforts use same-model higher-effort bounds (Argon medium/low 50). No lane/value entry; host transport proof remains required, including human exemption. See `docs/reports/aa-orchestrator-2026-11-13.md`.
- 0.63.0 full-lane rerank (against `docs/reports/aa-v5.0.1-extract-2026-11-13.json`): all six `value` lanes place the complete `aa_rebaseline.py value` chain first followed by their remaining scored fallbacks in prior relative order (`bulk-mechanical` moves its head from `gpt-6.1-sol medium` to `gpt-6.1-sol xhigh`), `coding-overflow` drops unscored `kimi`/`qwen`/`opencode` rows, and `fast-agentic` keeps its order while time-to-first-token is unpublished. See `docs/reports/aa-lane-rerank-2026-11-13.md`.

Previous approved snapshot `aa-v5.0.1-2026-11-13-v1` (2026-11-13, **approved** on 2026-11-13): 75 scored rows, 82 unknown,
1 reference. It adds Gemini 4 Hydrogen xhigh/high/medium/low (54/51/41/27), with the effort in the agy selector;
Hydrogen High sits right after Argon High in every lane that lists Argon. See `docs/reports/aa-rebaseline-2026-11-13.md`.

Previous approved snapshot `aa-v5.0.1-2026-11-12-v1` (2026-11-12, **approved** by the operator on 2026-11-12): same AA v5.0.1
capture, 71 scored rows, 82 unknown, 1 reference. Gemini 4 Carbon high/medium/low leave the reference rows and are
scored (60/58/54), with the effort in the agy selector; they need host proof like every other row.
See `docs/reports/aa-rebaseline-2026-11-12.md`.

Previous approved snapshot `aa-v5.0.1-2026-11-10-v1` (2026-11-10, approved by the operator on 2026-11-10):
AA Intelligence Index v5.0.1, 68 scored rows, 82 unknown, 4 reference. It adds Claude Fable 5.2
(max/xhigh/high/medium/low; Claude Code 2.1.321 or later). Rows v5.0.1 no longer scores move to
unknown without carrying their old score. Gemini 4 Carbon and Gemini 3.1 Pro are reference rows only.
See `docs/reports/aa-rebaseline-2026-11-10.md`.

Previous approved snapshot `aa-v4.3.2-2026-10-28-v1` (2026-10-28): 136 scored rows, 9 unknown;
adds agy-hosted Claude (vendor `gemini`): `claude-opus-5-5-{high,medium,low}` and `claude-sonnet-5-5-{high,medium,low}`,
scored with the same AA row as the native Claude config, listed in no lane, and needing host proof like every other row.

Previous snapshot `aa-v4.3.2-2026-10-27-v1` (2026-10-27): 130 scored rows, 9 unknown;
adds GPT-6.1 Terra at max/xhigh/high/medium/low/non-reasoning, which needs host proof like every other row.

Previous snapshot `aa-v4.3.2-2026-10-18-v1` (approved 2026-10-19): 124 scored rows, 9 unknown;
the three `gpt-5.4-mini` rows are scored again but listed in no lane, and need host proof like every other row.

Previous snapshot `aa-v4.3.2-2026-10-14-v1` (approved 2026-10-18): 121 scored rows, 12 unknown;
Argon High is a known selector requiring host proof, while Medium/Low remain unscored.

Previous Snapshot `aa-v4.3.2-2026-10-08-v1` is **approved by the operator on 2026-10-08**, not deployed: 120 scored rows.
The merged AA capture restores Sonnet 5.5 low and adds Haiku 5.5 at max/xhigh/high/medium/low.
The three operator-retired GPT-5.4 mini rows remain unknown and outside aliases/probes.
Anthropic's `claude-haiku-5-5` ID and all five efforts (Claude Code v2.1.293+) were officially confirmed on 2026-10-08; host transport remains unprobed.
Do not infer dispatchability from these AA scores; host transport probes are still required.


| Alias | Vendor | Model | Effort |
|---|---|---|---|
| Opus | claude | claude-opus-5 | max |
| Opus 5.5 | claude | claude-opus-5-5 | xhigh |
| Fable 5.2 | claude | claude-fable-5-2 | xhigh |
| Fable 5.1 | claude | claude-fable-5-1 | xhigh |
| Sonnet 5.5 | claude | claude-sonnet-5-5 | high |
| Haiku 5.5 | claude | claude-haiku-5-5 | medium |
| Haiku / Haiku 4.5 (legacy) | claude | claude-haiku-4-5 | - |
| Terra | codex | gpt-5.6-terra | max |
| Luna | codex | gpt-5.6-luna | max |
| GPT-6.3 Astra | codex | gpt-6.3-astra | xhigh |
| GPT-6.2 Astra | codex | gpt-6.2-astra | xhigh |
| GPT-6.2 Sol | codex | gpt-6.2-sol | medium |
| Astra | codex | gpt-6-astra | xhigh |
| GPT-6.1 Sol | codex | gpt-6.1-sol | xhigh |
| GPT-6.1 Terra | codex | gpt-6.1-terra | high |
| GPT-6 Sol | codex | gpt-6-sol | max |
| GPT-6 Luna | codex | gpt-6-luna | high |
| Grok 4.7 | grok | grok-4.7 | high |
| Gemini 3.8 Flash High | gemini | gemini-3.8-flash-high | - |
| Gemini 4 Argon High | gemini | gemini-4-argon-high | - |
| Gemini 4 Argon Medium | gemini | gemini-4-argon-medium | - |
| Gemini 4 Carbon High | gemini | gemini-4-carbon-high | - |
| Gemini 4 Carbon Medium | gemini | gemini-4-carbon-medium | - |
| Gemini 4 Carbon Low | gemini | gemini-4-carbon-low | - |
| Gemini 4 Hydrogen High | gemini | gemini-4-hydrogen-high | - |
| Gemini 4 Hydrogen Medium | gemini | gemini-4-hydrogen-medium | - |
| Gemini 4 Hydrogen Low | gemini | gemini-4-hydrogen-low | - |
| Gemini 4 Neon High | gemini | gemini-4-neon-high | - |
| Gemini 4 Neon Medium | gemini | gemini-4-neon-medium | - |
| Gemini 4 Neon Low | gemini | gemini-4-neon-low | - |
| Gemini 3.8 Flash Medium | gemini | gemini-3.8-flash-medium | - |
| Gemini 3.8 Flash Low | gemini | gemini-3.8-flash-low | - |
| Kimi | kimi | kimi-code/k3 | - |
| Qwen | qwen | qwen3.8-max | - |
| OpenCode | opencode | provider/model form, or `-` for its own default | - |
| OpenRouter | openrouter | explicit OpenRouter slug (e.g. anthropic/claude-sonnet-5) | - |

OpenCode was removed from the default `coding-overflow` chain in 0.63.0 because
it is unscored. Neither OpenCode nor OpenRouter is in the shipped `consult`
chain. They require a matching candidate in the effective lane and are still
subject to policy. OpenRouter is advise-only, uses its own API key, and requires
an explicit model slug. Do not substitute another vendor if the requested one
is missing.

Examples: "Ask Opus to challenge this architecture" →
`omnilane route --vendor claude --model claude-opus-5 --effort max consult "challenge this architecture"`.
「請 Grok 查最新公開資訊」→ `omnilane route --vendor grok consult "查最新公開資訊"`.
「哪個模型適合檢查大型 repo？」→ answer only.

### How your identity is read

Dispatch finds the nearest vendor CLI among your process's ancestors; nearest
wins, so a Codex worker started by a Claude session is a Codex caller. Claude,
Grok and Agy are read from their launch flags (`--model`, `--effort`). A Claude
caller is then read from its current turn, because the desktop app changes model
and effort without relaunching: omnilane binds the nearest `claude` to its
session through `sessions/<pid>.json` in `$CLAUDE_CONFIG_DIR` or `~/.claude` (pid
and process start time must match), requires `CLAUDE_CODE_SESSION_ID`, when
present, to name the same session, finds the unique
`projects/*/<sessionId>.jsonl`, and takes the model and effort of its latest
main-thread assistant record (the lower of `perTurnEffort` and `effort`; a
trailing `-YYYYMMDD` on the model id is dropped). Where they differ from the
launch flags they win, and `whoami` says `transcript <id8>: <model> at <effort>
(launch flags said …)`. Any missing or mismatched piece leaves the launch-flag
reading; only identity metadata is read, never message content, and
`OMNILANE_AA_CLAUDE_TRANSCRIPT=0` turns this off. Codex outside app-server is
read from `-m`/`--model` or `-c model=…` plus
`model_reasoning_effort`; a profile is not a selector. Codex app-server ignores
launch flags and reads the **current turn** instead: `CODEX_THREAD_ID` must match
between your process and codex's direct child, the rollout
`$CODEX_HOME/sessions/**/rollout-*-<thread>*.jsonl` most recently written must
carry that thread id, and its last `turn_context` must name a model and a turn
that has not ended. Missing, ambiguous or stale evidence refuses; there is no
config-default or other-thread fallback, and only identity metadata is read,
never message content. An explicit `--caller-context`, an identity inherited as a
worker, and the operator's `--operator-asserted-human` all take precedence over
this process reader; `OMNILANE_AA_CALLER_FROM_PROCESS=0` turns it off. This is host
request-selector evidence, not proof of the upstream provider's identity.

### The caller-context file

Only for the fallback in Step 1, or when you are handed one as a child.
`caller` must reproduce one `scored_configs` row of `config/aa-model-policy.json`
exactly, and `snapshot_id` must equal that registry's `snapshot.id`:

```json
{"schema_version": 1, "snapshot_id": "<registry snapshot.id>", "kind": "model",
 "caller": {"vendor": "claude", "model": "claude-opus-5-5", "effort": "high",
            "reasoning": "adaptive", "fallback": null},
 "inherited_ceiling": 52}
```

`inherited_ceiling` is your own row's score when you are the root caller, or the
ceiling you were handed when you are a child. Your effective ceiling is the lower
of the two. Pass it as `--caller-context /absolute/context.json`. Unknown
identities fail closed; no family name, displayed grade, retry or fallback grants
an uplift. The registry is frozen: its sha256 is pinned in
`scripts/lib/aa_policy.py`, so editing it fails the whole gate.

### What a job records

A CLI job stores the original authorizer, the narrowed child identity, the
decision and the registry snapshot; the provider process receives the child
identity, not yours. A retry keeps the original target and intersects your
current ceiling with the original one. A native handoff carries the same decision
and `worker_contract.caller_context_path`; give that context to the sub-agent
with the no-nested-dispatch rule. `OMNILANE_DEPTH` is an independent guard:
workers that try to dispatch are stopped.

For Gemini, the model id encodes the effort (`gemini-3.8-flash-high`); a matching
or absent `--effort` is accepted, a conflicting one is rejected.

### For the operator, not the model

Why the transport overlay goes stale, how `omnilane resign` re-signs it, evidence
tiers and hand re-signing: [docs/transport-overlay.md](../../../docs/transport-overlay.md).
First install and the daily re-sign job: the README.
