### When the target is your own harness, use your own sub-agent tool

If your harness has a sub-agent tool, prefer it over an external CLI for work
your own vendor's model will do: no second login, no overlay, no process to
supervise. It is a preference, not a rule. The plain `omnilane route …` of the
previous section always remains correct, and when it sends your own vendor's
model out through the CLI, dispatch prints a notice on stderr (not a refusal)
with the command that would have kept it inside. Two ways to stay inside:

**A. A worker on your own runtime — `--inherit`.** Your sub-agent, spawned with
**no model and no effort argument**, runs what you run, so it scores what you
score and can never be an upward dispatch. It needs no vendor CLI and no
transport overlay, and it works when your effort is unrecorded. Use it for
diagnosis, evidence gathering and work your own model is good enough for.

```sh
omnilane native-context --workdir /absolute/repo --inherits-caller-runtime
omnilane route --inherit --native-context /path/printed/above --workdir /absolute/repo <lane> "<task brief>"
```

Pass `--inherits-caller-runtime` only if it is true of your tool:

| Harness | True when |
|---|---|
| Claude Code | you call `Agent` with no `model` argument, the agent type's definition sets neither `model` (other than `inherit`) nor `effort`, and `CLAUDE_CODE_SUBAGENT_MODEL` is unset. The built-in general-purpose agent qualifies; a custom or plugin agent with its own frontmatter does not. Such a worker follows the session's current effort, including a change made mid-session (observed: the session switched to max and an inherited worker ran max on all 66 of its records) |
| Codex | you call `collaboration.spawn_agent` with no model and no effort |
| Grok Build | you call `spawn_subagent` with no `model` argument and `[subagents.models]` pins nothing for the agent type (the bundled `general-purpose` is `model: inherit`). Model and effort inheritance observed on grok 1.0.41: parent grok-4.7/high, child grok-4.7/high. Harness name `grok-build` |
| Hermes | `delegation.model` is not configured: `delegate_task` takes no model argument, and the child then runs the parent's model. omnilane cannot read a Hermes caller; state it as described below |
| OpenClaw | you call `sessions_spawn` with no `model` or `thinking` argument, and no `agents.defaults.subagents.model` or `.thinking` pin (or per-agent pin) differs from your own. omnilane cannot read an OpenClaw caller; state it as described below. No cycle has been run |
| Antigravity | Antigravity Desktop (`antigravity-desktop`) caller identity is read from `/Applications/Antigravity.app/Contents/Resources/bin/language_server` (direct parent `/Applications/Antigravity.app/Contents/MacOS/Antigravity`), `ANTIGRAVITY_CONVERSATION_ID`, and `~/.gemini/antigravity/conversations/<uuid>.db` (`executor_metadata` unique maximum `idx`, SQL-bounded `data`, protobuf path `10.1.28` validated against known `gemini-*` models in the local policy table) for measured, authority-eligible Gemini models; derived bounds, unrecognized selectors, and non-Gemini models are refused without echoing untrusted field text. Neither macOS `KERN_PROCARGS2` nor Linux `/proc/<pid>/environ` offers a single-key environment syscall, so that block and the size-bounded `executor_metadata.data` BLOB are parsed in local process memory to retain only `ANTIGRAVITY_CONVERSATION_ID` and `10.1.28` (never persisted, printed, or echoed in errors); maximum-`idx` selection uses the latest persisted row for the conversation, with current-turn binding explicitly unverified (0.63.1); concurrent or unpersisted turns are a known limitation. `agy` CLI 1.2.12 still exposes only a session-level `--agent` and no sub-agent tool; do not assert CLI sub-agent inheritance |

Here the lane is only a label for what kind of work it is; it is not checked
against your ceiling, because no lane target runs. The handoff says
`effort: "inherited"`, `model_override: false` and
**`satisfies_lane_target: false`**, and you report it that way: "my own sub-agent
did this", never "hardest-coding did this". So it is not a way around a lane that
needs a stronger model than you: work that needs that model still needs that
model, and that dispatch is still refused.

`--inherit` accepts `--mode work --workdir DIR` and `--timeout N` (the deadline
you enforce on the sub-agent; default 600). It takes no
`--vendor`/`--model`/`--effort`, has no CLI fallback, and refuses `--background`,
`--live`, `--thread`, `--mode sysops`, `--job-timeout` and `--idle-timeout`.

If `whoami` cannot read you even when run alone, `--inherit` still works on your
own statement — add `--vendor <yours> --model <the model you really run>` to
`native-context`. The handoff then says `caller_identity_verified: false` and
carries no ceiling; completion is checked against what you stated. A lane
dispatch that is refused only because you are unread (`missing-caller-context`)
and that carries such a file as `--native-context` becomes this same handoff by
itself: stderr says "falling back to --inherit", and the handoff gains a
`fallback` object naming the lane and the stored refusal. Report it as your own
sub-agent's work; it never satisfies the lane. There is no fallback for an
explicit `--vendor`/`--model`/`--effort`, for `--executor cli`, or for the
CLI-only flags above, and none without a file that states your model: dispatch
does not guess an identity for you. Without `--native-context`, that file can be
the host's: the operator runs `omnilane native-context --install` once from a
terminal, and dispatch then uses the file of the harness its environment names
(stderr: "using the host capability file"). It holds the model the harness is
configured to start with, so if you were started with another model, completion
fails; say so in your report rather than retrying. A changed file is not used,
but nothing prevents a change: do not edit it.

Hermes and OpenClaw callers are always in this case. From Hermes:

```sh
omnilane native-context --vendor V --model M --harness hermes --inherits-caller-runtime --workdir /absolute/repo
omnilane route --inherit --native-context /path/printed/above --workdir /absolute/repo <lane> "<task brief>"
```

If a vendor CLI is an ancestor of the Hermes process (Hermes started from a
Claude Code shell, for example), set `OMNILANE_AA_CALLER_FROM_PROCESS=0`;
otherwise omnilane reads the outer CLI as the caller and `native-context` refuses
the contradiction.

**B. A specific model your sub-agent tool can select.** Describe your tool's real
contract in a capability file (start from `omnilane native-context`, add rows for
the exact model/effort pairs your tool accepts) and pass it:

```sh
omnilane route --native-context /absolute/capability.json --workdir /absolute/repo <lane> "<task brief>"
```

A row matches only on the exact model, effort, mode, workdir, tools, isolation
(`shared-inherited`: a native sub-agent shares your tools and filesystem, there
is no OS sandbox) and lifecycle (`single-shot`). Same vendor is not same model;
nothing is inferred from installed CLIs. `--executor native` fails instead of
falling back; `--executor cli` forces the external CLI. With a Codex model
override use `fork_turns: "none"` or a bounded count, never `"all"`.

Instead of adding those rows to every file by hand, a host declares its extra
pairs once in `$OMNILANE_HOME/native-rows.json`:

```json
{"schema_version": 1, "harnesses": {"claude-code": [
  {"model": "claude-opus-5-5", "efforts": ["medium", "high", "xhigh"]},
  {"model": "claude-fable-5-2", "efforts": ["low"]}]}}
```

`omnilane native-context` then appends one row per declared model for your
harness, with the workdirs and modes you asked for. `--host-rows FILE` reads
another file; `--no-host-rows` skips it. Every pair must be a scored
configuration for your vendor, or nothing is written (exit 2). A host-asserted
caller (the statement in A) skips the file; it serves `--inherit` only.

In Claude Code each such row is one agent definition per model and effort, named
`omnilane-<model>-<effort>` (e.g. `omnilane-claude-opus-5-5-medium`), with
frontmatter `model: <exact id>`, `effort: <effort>` and `disallowedTools: Agent`,
plus a PreToolUse Bash hook in the definition that refuses
`omnilane route|goal|native-context` and running `dispatch.sh`. Call `Agent` with
`subagent_type` set to that name and no `model` argument. These definitions set
`model` and `effort`, so they serve B, never `--inherits-caller-runtime`. A
definition added during a turn is not callable in that turn ("Agent type … not
found"); it loads at the next turn. Every Claude Code sub-agent loads the full
CLAUDE.md hierarchy, so even a one-word reply costs noticeably.

**Both A and B print a PENDING handoff as one JSON object on stdout, not a
result.** Its `job_id`, `task`, `workdir`, `mode`, `timeout` and
`worker_contract` are what you need. You then:

1. Call your own sub-agent tool with the handoff's task, workdir, mode and
   deadline, and tell it: no nested delegation.
2. Verify its result yourself.
3. Write a completion file and ingest it:

```json
{"schema_version": 1, "job_id": "<from the handoff>", "agent_id": "<the real agent id>",
 "runtime": {"vendor": "<v>", "model": "<exact model>", "effort": "<observed, or \"unknown\">",
             "harness": "<as in the handoff>", "backend": "<your agent tool's name>"},
 "outcome": "success", "result": "<public summary, not raw logs>",
 "evidence": ["<command/result or artifact reference>"]}
```

```sh
omnilane jobs --json complete-native JOB_ID /absolute/completion.json
omnilane jobs --json status JOB_ID
```

`outcome` is `"success"` or `"failure"`; report a failure as a failure. `vendor`,
`model` and `harness` must equal the handoff's; a mismatch is rejected. In Claude
Code, read `runtime.model` and `runtime.effort` from the sub-agent transcript
`~/.claude/projects/<project>/<sessionId>/subagents/agent-<id>.jsonl`: every
assistant record carries `message.model` and `effort`, and `agent-<id>.meta.json`
beside it records `agentType`.
Never report completion before ingestion. Background, live, named-thread,
multi-round, vote, `sysops` and hard-isolation work stays on the CLI path. Reuse
of an existing agent, cancellation and the strict schemas are in
[docs/native-executor.md](../../../docs/native-executor.md).
