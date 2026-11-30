# Native executor protocol (v1)

`native` means a **caller-owned agent tool**, not a shell executable. Omnilane
resolves a lane, checks explicitly supplied capabilities, and emits a pending
handoff. The host executes the declared new/reuse strategy and ingests its actual result separately.
Creating a handoff is not task success. Native delegation still counts as
delegation when commander and worker use the same exact model.

## Selection and terminal compatibility

```sh
# Standalone terminal: no native capability context, legacy CLI selection.
omnilane route --dry-run hardest-coding "Review the change"
omnilane route --executor cli --dry-run hardest-coding "Review the change"

# Host-generated capability file: native when ALL requirements match.
omnilane route --executor auto --native-context /absolute/capability.json \
  --workdir /absolute/repo --dry-run hardest-coding "Review the change"

# Fail closed instead of falling back. JSON on stdout; no provider is called.
omnilane route --executor native --native-context /absolute/capability.json \
  --workdir /absolute/repo hardest-coding "Review the change"
```

Native-aware selection fixes the first configured lane candidate (or the
explicit `--vendor` row) **before** checking native or CLI availability.
`--model` and `--effort` override that row without renaming either value. No
model aliases/family inference or vendor substitution are performed. A native
rejection in `auto` may use only that same resolved target's CLI; if it is
missing, exit 4 rather than walk another vendor's fallback chain. Without a
context, `auto` and forced `cli` preserve the historical available-CLI chain.
`--executor cli` ignores the native context. CLI plans and metadata include
`executor=cli` and a reason; native plans are JSON.

`--executor native` returns exit 2 for missing/incompatible capability context.
Malformed contexts are errors even in `auto`, not invitations to call a CLI.
Native protocol support requires Python 3.9+ on the local host; the unchanged
terminal path does not acquire that dependency. `--list` / `--explain` retain
their legacy CLI-availability meaning and do not advertise native readiness.

## Capability context

The caller constructs this object from the **currently exposed tool contract**
and its known runtime, not credentials, installed binaries, environment sniffing,
or model family guesses. These example model/harness values are slots, not a
catalog. Paths must be existing absolute directories (canonicalized for exact
comparison; a parent directory does not grant child workdirs).

```json
{
  "schema_version": 1,
  "harness": "HARNESS_FROM_RUNTIME",
  "vendor": "codex",
  "current_model": "MODEL_FROM_RUNTIME",
  "requirements": {
    "tools": [],
    "isolation": "shared-inherited",
    "lifecycle": "single-shot"
  },
  "capabilities": [{
    "model": "EXACT_SUPPORTED_MODEL",
    "efforts": ["EXACT_SUPPORTED_EFFORT"],
    "modes": ["advise"],
    "workdirs": ["/absolute/repo"],
    "tools": [],
    "isolations": ["shared-inherited"],
    "lifecycles": ["single-shot"]
  }]
}
```

Every field shown except `current_model` is required. Capability rows describe
joint constraints; permission from separate rows is never combined. All arrays
except `tools` must be nonempty. `current_model` is only needed when the routed
model is absent or `-`; when the route explicitly selects an exact supported
model, the caller may omit an unknown current model. The effort string is
matched exactly; an absent effort or `-` is unknown, so native rejects it until
the caller supplies a known explicit `--effort`. Model names are never
hardcoded in the engine.

Codex `collaboration.spawn_agent` exposes no sandbox, tool allowlist, or
workdir restriction parameter and inherits the parent's tool/filesystem access.
Its honest native capability uses `shared-inherited` in both the request and the
same matching capability row. `tools: []` means no tool restriction is
requested or advertised. `advise` and `work` remain task intent; the matched
workdir is task context, not an OS boundary. Requests for hard `read-only`,
`workspace-write`, or any other unsupported isolation never become shared
native jobs: `auto` stays on the same resolved model through CLI, while forced
native fails closed.

### Generating the capability file

`omnilane native-context [--workdir DIR]... [--mode advise|work]... [--harness NAME]
[--inherits-caller-runtime] [--host-rows FILE | --no-host-rows] [--out FILE]`
writes a capability file for the harness it runs under and prints the path.
Vendor, current model and current effort are read the way `omnilane whoami`
reads them; nothing is inferred from installed CLIs. It emits one capability
row: the caller's own model at its own effort, followed by any host-declared rows
(below). A caller whose effort is unrecorded gets `efforts: ["unverified"]`, which
matches no lane target, so that file serves `--inherit` only. Rows for other
models are the host's to add, from its real agent-tool contract: by hand, or once
per host in the rows file.

For a Claude caller the launch flags are read first; then omnilane binds the
nearest `claude` ancestor to its session through `sessions/<pid>.json` in
`$CLAUDE_CONFIG_DIR` or `~/.claude` (pid and process start time must match),
requires `CLAUDE_CODE_SESSION_ID`, when present, to name the same session, finds
the unique `projects/*/<sessionId>.jsonl`, and takes the model (a trailing
`-YYYYMMDD` dropped) and the effort (the lower of `perTurnEffort` and `effort`)
of the latest main-thread assistant record. Where they differ from the launch
flags they win, and `whoami` says
`transcript <id8>: <model> at <effort> (launch flags said …)`. Missing or
mismatched session-binding metadata leaves the launch-flag reading as before.
Once the current main-thread record is bound, a missing model or unrecognized
effort refuses identity lookup. A missing effort uses that model's lowest scored
row with `effort_unverified`, even if an unspecified-effort default is scored.
If the nearest earlier complete record names a different model, the missing-effort
case refuses rather than borrowing its effort or raising its previous ceiling.
With no earlier complete record in the bounded tail, the guarantee is only the
current model's floor. Only identity metadata is read, never message content;
`OMNILANE_AA_CLAUDE_TRANSCRIPT=0` turns it off.
The reason is that the desktop app changes model and effort without relaunching:
launch flags said `--effort xhigh` while every turn ran at `max`, and a
mid-session lowering would otherwise overstate the ceiling.

Claude Mythos 5.2 keeps its own caller identity. At a recorded effort of
`high`, its score is 62. A lower inherited ceiling still applies. The five
scores come from Fable 5.2 at the matching effort. A Mythos target needs its
own verified selector on the host. [Score evidence](reports/claude-mythos-5-2-scores.md)

For an Antigravity Desktop caller (`antigravity-desktop`), omnilane walks up the
process tree to `/Applications/Antigravity.app/Contents/Resources/bin/language_server`
and requires its direct parent executable to be `/Applications/Antigravity.app/Contents/MacOS/Antigravity`
(exact `realpath` match, never short process names). Because `language_server` is
shared across conversations and neither macOS (`KERN_PROCARGS2`) nor Linux
(`/proc/<pid>/environ`) provides a kernel syscall for a single environment key,
omnilane parses that initial-environment buffer in local process memory and
retains only `ANTIGRAVITY_CONVERSATION_ID` (a standard UUID) from the current
process and the direct child, discarding all other environment variables (such as
`ANTIGRAVITY_CSRF_TOKEN` and `ANTIGRAVITY_LS_ADDRESS`) without persisting,
printing, or echoing them in errors. It then opens
`~/.gemini/antigravity/conversations/<uuid>.db` read-only (`mode=ro`, regular
file owned by the current uid, no symlinks) and queries `executor_metadata` with
`ORDER BY idx DESC LIMIT 2` and a SQL `length(data) <= 262144` guard (rejecting
`NULL` or non-integer `idx`, duplicate maximum `idx`, and oversized BLOBs before
materializing them in Python). From the bounded `data` BLOB in local memory it
extracts only the single UTF-8 `<model>-<effort>` string at protobuf path
`10.1.28` (strict 64-bit varint decoding, matching `<model>` against the known
`gemini-*` models in the local AA policy table, never regex-scanning, and never
echoing malformed or unrecognized field text in errors). Selecting the unique maximum `idx` assumes the
conversation database's latest persisted `executor_metadata` row corresponds to
the active turn; concurrent turns in the same conversation or an unpersisted
mid-session model switch before DB flush are known limitations. Only measured,
authority-eligible `gemini` rows in the policy table are accepted (derived or
authority-ineligible bounds cannot supply caller authority); non-Gemini
models in Antigravity are refused. Because `~/.gemini/antigravity/conversations/<uuid>.db`
is user-owned (`0600`) with no immutable flags or ACLs, any program running as
the same OS user can overwrite it; its trust level matches Codex's
`CODEX_THREAD_ID` plus rollout file (host-self-reported, not tamper-proof).
Run `omnilane` as the only command of the tool call (with no `;`, `&&`, `|`,
subshell or `VAR=value` shell prefix; use `env VAR=value` if needed), so the
direct child of `language_server` does not stay `/bin/zsh`, whose macOS
platform-binary protections hide its initial environment from `KERN_PROCARGS2`.

A host declares the extra model/effort pairs its sub-agent tool can run once, in
`$OMNILANE_HOME/native-rows.json`:

```json
{"schema_version": 1, "harnesses": {"claude-code": [
  {"model": "claude-opus-5-5", "efforts": ["medium", "high", "xhigh"]},
  {"model": "claude-fable-5-2", "efforts": ["low"]}]}}
```

`native-context` appends one capability row per declared model for the caller's
harness, with the requested workdirs and modes, so no per-workdir hand edit is
needed. `--host-rows FILE` uses another file and `--no-host-rows` skips it. Every
pair must be a scored configuration for the caller's vendor, or nothing is
written (exit 2). A host-asserted caller skips the file; it serves `--inherit`
only.

In Claude Code a declared row is realised by one agent definition per model and
effort, named `omnilane-<model>-<effort>` (e.g.
`omnilane-claude-opus-5-5-medium`), with frontmatter `model: <exact id>`,
`effort: <effort>` and `disallowedTools: Agent`, plus a PreToolUse Bash hook in
the definition that refuses `omnilane route|goal|native-context` and running
`dispatch.sh`. The host calls `Agent` with `subagent_type` set to that name and
no `model` argument. Because the definition sets `model` and `effort`, it never
qualifies for `--inherits-caller-runtime`. A definition added during a turn is
not callable in that same turn ("Agent type … not found"); it loads at the next
turn. Evidence for completion: the sub-agent transcript
`~/.claude/projects/<project>/<sessionId>/subagents/agent-<id>.jsonl` records
`message.model` and `effort` on every assistant record, and
`agent-<id>.meta.json` records `agentType`. Every Claude Code sub-agent loads the
full CLAUDE.md hierarchy, so even a one-word reply costs noticeably.

`inherits_caller_runtime: true` is written only when the host passes
`--inherits-caller-runtime`. It is the host's statement that its sub-agent tool,
given no model override, runs the caller's model and effort.

What this release has and has not verified about each harness's sub-agent tool:

| Harness | Sub-agent tool | Status |
|---|---|---|
| Codex | `collaboration.spawn_agent`; a model override requires `fork_turns: "none"` or a bounded count | documented above from the tool contract; inheritance without an override is host-asserted |
| Claude Code | `Agent` tool; optional `model` override | documented (code.claude.com/docs/en/sub-agents, read 2026-09-20). Model resolves in this order: the per-invocation `model` parameter, the agent definition's `model` frontmatter, `CLAUDE_CODE_SUBAGENT_MODEL`, then the main conversation's model. Effort: the definition's `effort` frontmatter overrides the session level and its default is "inherits from session". So a host may pass `--inherits-caller-runtime` only when it spawns with no `model` argument, the agent type's definition sets neither `model` (other than `inherit`) nor `effort`, and `CLAUDE_CODE_SUBAGENT_MODEL` is unset; the built-in general-purpose agent meets the definition part. Two full `--inherit` cycles on 2026-09-20 under those conditions reported the parent's exact model. The worker cannot see its own effort; the host reads it from the sub-agent transcript (above) instead of reporting `runtime.effort: "unknown"`. Effort inheritance is observed: an inherited worker follows the session's current effort, and after the session switched to max, one ran max on all 66 of its records |
| Grok Build | `spawn_subagent`; agent types `general-purpose`, `explore`, `plan` and user-defined ones; optional `model` argument | model: documented in the subagent guide embedded in grok 1.0.34 — "By default a subagent inherits the parent session's model"; only `[subagents.models].<agent>` in the config (highest priority) or the agent definition's `model` overrides that, and the bundled `general-purpose` definition says `model: inherit`. Effort: a definition may carry an `effort` override; no statement of the default was found in that guide. Observed on grok 1.0.41 (MacStudio and MacMini, 2026-09-30): model and effort are inherited; a parent at grok-4.7/high spawned a `general-purpose` child that ran grok-4.7/high, per `~/.grok/sessions/<cwd>/<child>/summary.json` (`current_model_id`, `reasoning_effort`). Two full `--inherit` cycles completed from a headless `grok -p` controller. Harness name `grok-build`. A pin is `[subagents.models].<type>` or the tool's `model` argument |
| Hermes | `delegate_task` (Hermes 0.19.0); no per-call model argument | the child uses `delegation.model` if configured, else the parent's model (`tools/delegate_tool.py`: `effective_model = model or parent_agent.model`). omnilane cannot read a Hermes caller, so the host states it: `omnilane native-context --vendor V --model M --harness hermes --inherits-caller-runtime`, then `route --inherit`. If an outer vendor CLI is an ancestor of the Hermes process (e.g. Hermes started from a Claude Code shell), set `OMNILANE_AA_CALLER_FROM_PROCESS=0`; otherwise omnilane reads the outer CLI as the caller and `native-context` refuses the contradiction. Evidence: `~/.hermes/state.db`, table `sessions`, holds the child row (`source` `subagent`, `model`, `parent_session_id`). One full cycle completed on 2026-09-30 (grok-4.7 via xai-oauth) |
| OpenClaw | `sessions_spawn` (OpenClaw 2026.9.6); optional per-call `model` and `thinking` | native sub-agents inherit the caller's model and thinking unless `agents.defaults.subagents.model` / `.thinking` (or the per-agent setting) is set. omnilane cannot read an OpenClaw caller: host statement, `--inherit` only. `--inherits-caller-runtime` is true only when no `subagents.model` pin differs from the caller's model; because the statement also covers effort, a `.thinking` pin that differs from the caller's thinking makes it false as well. No cycle has been run |
| Antigravity | — | `agy` 1.2.7 exposed `--agent`, `--model` and `--effort` for the session and its help named no sub-agent spawning surface; `agy` 1.2.12 still exposes only a session-level `--agent` and no sub-agent tool. No `--inherit` cycle has been run |

### Inherited worker (`--inherit`)

`dispatch.sh --inherit --native-context FILE <lane> "<task>"` plans a native
worker spawned with no model override. `aa_policy.decide_inherited` allows it
with code `native-inherited-allowed`: the worker runs the caller's runtime, so
its score equals the caller's and the downward rule holds by construction, with
or without a recorded effort. No target configuration is resolved
(`target_config_id: null`, `target: {"inherit": true, ...}`), the transport
overlay is not consulted, and there is no CLI fallback: a host that cannot take
it gets `native-inherit-unavailable` with `failed_gate: "native-capability"` and
the `omnilane native-context` command. The plan carries `inherit: true`,
`effort: "inherited"`, `worker_contract.model_override: false`,
`inherit_caller_runtime: true` and `satisfies_lane_target: false`. The capability
file must set `inherits_caller_runtime: true`, name the caller's vendor and
model, and hold a new-agent row for that model matching mode, workdir, tools,
`shared-inherited` and `single-shot`; effort is deliberately not matched.

When no caller identity reaches the gate, the file's `vendor` and `current_model`
stand as the host's statement and the decision is
`native-inherited-unverified-caller` (`caller_kind: "model-unverified"`,
`caller_identity_verified: false`, `caller_identity_source: "host-asserted"`). It
has no `effective_ceiling`, publishes neither `aa-authorizer.json` nor
`aa-child-context.json`, and `jobs status` shows `caller_identity_verified: false`
and `satisfies_lane_target: false`. A file with no `current_model` is refused as
`missing-caller-context`.

A lane dispatch reaches the same handoff on its own. When every candidate of the
lane is refused as `missing-caller-context` and the dispatch carried a
`--native-context` file with `inherits_caller_runtime: true` and a
`current_model`, dispatch prints the refusal and its summary line, then re-runs
itself with `--inherit` and prints "falling back to --inherit". The handoff adds
`fallback: {"from": "lane-dispatch", "lane", "refused_code",
"lane_refusal_evidence", "satisfies_lane_target": false, "report_as"}`. It does
not fall back for an explicit vendor/model/effort target, `--executor cli`,
`--background`, `--live`, `--thread`, `--mode sysops`, `--job-timeout` or
`--idle-timeout`, for any other refusal code (an unreadable `--caller-context`
file is `invalid-policy-input`, which may also mean a broken registry), or when
the file does not state the model; stderr then says which of these stopped it.
`OMNILANE_INHERIT_FALLBACK=1` marks the re-run, so it never falls back twice.

With no `--native-context` at all, the fallback uses the host's own file for the
harness it runs under, `$OMNILANE_HOME/native-context/host/<harness>.json`:

- `omnilane native-context --install [--harness codex|claude-code]`, run from a
  terminal, writes it from the harness's own configuration: Codex
  `$CODEX_HOME/config.toml` (`profiles.<profile>.model` when `profile` is set,
  otherwise `model`), Claude Code `settings.json` under `$CLAUDE_CONFIG_DIR` or
  `~/.claude` (`env.ANTHROPIC_MODEL`, otherwise `model`). A name that is not an
  exact scored model is mapped through `config/model-aliases.json` (`opus[1m]` →
  `claude-opus-5-5`, `sonnet` → `claude-sonnet-5-5`); a name with no mapping
  writes nothing and the command says which one is missing. Claude Code resolves
  an alias from a catalog built into each release (a served catalog can override
  it), separately per provider, so the rows hold for the first-party provider and
  the CLI versions their evidence names (`sonnet`: 2.1.299–2.1.304); install
  refuses when settings or the environment select another provider
  (`CLAUDE_CODE_USE_BEDROCK`, `_VERTEX`, `_FOUNDRY`, `_MANTLE`, `_ANTHROPIC_AWS`,
  `_ANTHROPIC_GOOGLE_CLOUD`, `_GATEWAY`). Re-check the rows, and reinstall, when the
  CLI adds a model family. The file has no workdir and no mode, is
  marked `source: host-config` and `caller_identity_verified: false`, and gets an
  install record (sha256, size, mtime) next to it. `--install` refuses to run
  inside a harness, as a guard against accidents.
- The harness is read only from the variables the harness itself sets
  (`CODEX_THREAD_ID` or `CODEX_SANDBOX`; `CLAUDECODE=1` or
  `CLAUDE_CODE_ENTRYPOINT`). None of them, or the signals of more than one
  harness, is a refusal: dispatch does not pick a file.
- The file is used only if it is a regular file owned by this user, not
  group/world-writable, and still matches its install record. `native.py`
  rebuilds the capability context in memory with this call's `--workdir` and
  `--mode`, so nothing is written: a read-only Codex sandbox (seatbelt) can read
  `~/.omnilane` but cannot write even a temp file. Publishing a real (not
  `--dry-run`) handoff still creates a job under `~/.omnilane/jobs`, which such a
  sandbox refuses like any other dispatch.
- The handoff's `fallback.host_context` names the file and says
  `model_may_differ_from_session: true`.

Limits, stated plainly. The install record shows that a file changed; it does
not prevent the change: a model runs as the same user who installed the file and
can rewrite the file and its record. That is accepted because an inherited worker
never scores above its caller and completion is still checked against the stated
model. The file holds the model a new session starts with: a session started
with `--model`, another profile, or switched mid-conversation may run a different
one, and its completion is then refused rather than recorded under the wrong
model.

`omnilane native-context --vendor V --model M` writes
such a file only when the identity cannot be read or resolved, marks it
`caller_identity_verified: false`, and exits 2 if the statement contradicts an
identity it can read. This exists for a caller that cannot be read, for example a
codex command wrapped in `;`, `&&` or a pipe, where the shell codex started stays
between codex and the command and carries no `CODEX_THREAD_ID` of its own; run
alone, the same command is read. Lane dispatch from an unread caller is refused.
Completion checks vendor, model and harness; `runtime.effort` is whatever the
host observed. A human operator, an unidentified caller, `--vendor`/`--model`/
`--effort`/`--target-config`, and every CLI-only lifecycle are refused.

Native supports only a caller-supervised single task. `--background`, explicit
`--live` / `--single-shot`, `--thread`, `sysops`, explicit/environment whole-job
or idle watchdogs, vote/multi-round and `exec` arbitration paths stay CLI or
reject forced native. The handoff's `timeout` is a caller-enforced deadline,
not a shell watchdog. Native has no durable worker, FIFO, implicit follow-up,
CLI lock, scheduling, or inherited named session. Supplying a context does not
change `routing.yaml`, `routing.local.yaml`, or host configuration.

## Handoff, completion and cancellation

Native route stdout is one JSON object: `schema_version`, `executor`,
`executor_reason`, `vendor`, `model`, `effort`, `harness`, `lane`, `task`,
`mode`, `workdir`, `requirements`, `timeout`, `worker_contract`, `job_id`,
`task_id`, `agent_id`, `state`, `provider_invoked`, `job_state_created`.
Normal routing returns `state=pending`, equal task/job IDs and null agent ID.
Dry run returns `state=planned`, null IDs and creates neither job store nor job.
Dry run does not read task stdin. It never spawns or calls a provider.

`worker_contract` records `no_nested_dispatch`, the matched
`shared-inherited` isolation, that mode is task intent, and that the caller owns
deadline enforcement. It does not claim tool or filesystem restriction.

The host invokes its real agent tool with the resolved model and effort, then
passes the workdir, mode, task, and deadline as task intent rather than claimed
tool or filesystem enforcement. With an explicit model override, Codex must use
`fork_turns: "none"` (or a bounded positive history count), never
`fork_turns: "all"`:

```javascript
collaboration.spawn_agent({
  task_name: "native_shared_smoke",
  fork_turns: "none",
  model: handoff.model,
  reasoning_effort: handoff.effort,
  message: "Shared/inherited access. Do not delegate. Intended workdir: " +
           handoff.workdir + ". Deadline: " + handoff.timeout +
           " seconds. Task: " + handoff.task
})
```

The call does not establish a filesystem boundary. The parent keeps the actual
agent ID, waits for the real outcome, independently verifies the public result,
and only then writes **public, sanitized** completion input:

```json
{
  "schema_version": 1,
  "job_id": "JOB_ID_FROM_HANDOFF",
  "agent_id": "ACTUAL_AGENT_ID",
  "runtime": {
    "vendor": "codex",
    "model": "ACTUAL_EXACT_MODEL",
    "effort": "ACTUAL_EFFORT",
    "harness": "ACTUAL_HARNESS",
    "backend": "ACTUAL_AGENT_TOOL_BACKEND"
  },
  "outcome": "success",
  "result": "Public result summary, not raw logs",
  "evidence": ["Public command/result or artifact reference"]
}
```

```sh
omnilane jobs --json status JOB_ID
omnilane jobs --json complete-native JOB_ID /absolute/completion.json
omnilane jobs --json result JOB_ID
omnilane jobs --json list --status pending
omnilane jobs --json cancel JOB_ID
```

The reusable `jobs complete-native` interface checks the actual runtime's
vendor/model/effort/harness against the resolved request, requires agent ID,
backend, outcome (`success` or `failure`), result and nonempty evidence, and
rejects malformed/extra fields, symlinks, oversized inputs and duplicate JSON
keys. Missing/invalid/duplicate completions leave state unchanged. Completion
and cancellation share a per-job lock and an atomic state replacement.

`pending -> completed` exposes `state=done`, `native_state=completed`, exit 0
for success or 1 for failure. Ingestion itself returns 0 for a valid failure
record; `jobs result` returns the recorded exit code. `pending -> cancelled`
records exit 143 and permanently rejects later completion. Neither transition
signals a PID. If an agent was already spawned, **the caller must cancel it
using that agent tool separately**; cancelling the record cannot stop it.

Data lives under `$OMNILANE_HOME/jobs/ID/`: `task.txt`, `meta.json`,
`native.json` and `native.lock`. Creation writes all four 0600 files inside a
0700 hidden same-filesystem staging directory, then atomically renames it to the
final ID under a private publication lock. Listing only accepts final ID names,
so it never observes construction or an interrupted hidden stage. Normal
failures clean only the creator's own stage; collisions leave the existing
final directory untouched. `native.lock` serializes `complete-native` and
`cancel` only: each replaces `native.json` in one step, so readers need no lock,
and no command writes output while holding it. The context itself and raw provider logs are not
stored. Completion is a
caller attestation, not independent backend authentication or proof that the
model honored the task; the parent still verifies evidence. Do not submit
tokens, cookies, credential/session/cache values or raw logs in any public field.

Native jobs work with `list`, `status`, `result`, `wait`, `cancel`,
`complete-native`, `stats` and `recommend`. Native `send`, `watch`, `close`,
`retry`, `tail`, and `rm` reject; inspect status while the host owns execution.
`prune` skips native jobs.
Do not use CLI-only UI/audit/goal-loop summaries as native acceptance evidence.

## Explicit existing-agent reuse（明示重用）

協定版本：2026-09-07。
Default `agent_strategy` is `new`; exhausted creation capacity never silently becomes reuse.
Explicit `reuse` keeps the existing context and uses caller-owned `collaboration.followup_task`,
not `collaboration.spawn_agent`. This remains one supervised task, not an automatic loop.

Reuse extends the v1 capability object (values must be caller-observed, not inferred):

```json
{
  "schema_version": 1,
  "harness": "codex",
  "vendor": "codex",
  "current_model": "gpt-6-astra",
  "current_effort": "medium",
  "agent_strategy": "reuse",
  "preserve_existing_context": true,
  "new_agent_capacity": "exhausted",
  "existing_agent": {
    "agent_id": "/root/EXISTING_AGENT",
    "vendor": "codex",
    "model": "gpt-6-astra",
    "effort": "medium",
    "harness": "codex",
    "state": "idle",
    "observed_by": "caller",
    "evidence": ["Caller-observed creation configuration and current idle state"]
  },
  "requirements": {"tools": [], "isolation": "shared-inherited", "lifecycle": "single-shot"},
  "capabilities": [{
    "model": "gpt-6-astra", "efforts": ["medium"], "modes": ["advise"],
    "workdirs": ["/absolute/repo"], "tools": [],
    "isolations": ["shared-inherited"], "lifecycles": ["single-shot"],
    "agent_strategy": "reuse", "existing_agent_id": "/root/EXISTING_AGENT"
  }]
}
```

Reuse requires routed vendor/model/effort/harness and existing runtime to match exactly.
`current_model` and `current_effort` must match too; capability rows/agent IDs are never combined.
The idle declaration is caller evidence, not provider authentication or a reservation. Recheck idle
immediately before followup; the tool may still fail. Model self-description is not creation evidence.
Retained context may contain old instructions, so supply the new task boundary and existing AA child contract.

Missing evidence is malformed context. Busy/unknown state, missing preservation, identity/strategy mismatch,
hard isolation or unsupported lifecycle yield no reuse handoff. Forced native rejects; auto may choose
only the original exact target's CLI for a well-formed but incompatible context.
`new_agent_capacity` accepts available/exhausted/unknown; exhausted rejects new native selection.
Unknown retains the old pending-handoff behavior, never asserts that an agent successfully started.

Plans/status/results preserve `agent_strategy`, `existing_agent_id`, `preserve_existing_context`.
Pending reuse `agent_id` identifies the existing target, not proof followup ran.
`worker_contract.backend` is `collaboration.followup_task`; `reuse_observation` records the caller's evidence.

```javascript
collaboration.followup_task({
  target: handoff.existing_agent_id,
  message: "Keep existing context. Shared/inherited access; do not delegate. " +
           "Apply the handoff's AA child context and task boundary. " + handoff.task
})
```

After real response and independent verification, ingest the normal completion object with
`agent_strategy: "reuse"`, exact existing `agent_id`, and runtime backend `collaboration.followup_task`.
Different strategy/ID/backend is rejected without completing the job; duplicate completion is rejected.
New completions may omit strategy or supply `new`, but must not claim the followup backend.
Both strategies retain AA preflight, approved original registry bytes, child context, atomic publication,
and per-job completion/cancellation locking. Reuse adds no automatic creation, permission upgrade or service.

Offline coverage: `TMPDIR="$PWD/.native-test-artifacts/tmp" python3
tests/test_native_executor.py`. Those fixtures are not a live native smoke.
