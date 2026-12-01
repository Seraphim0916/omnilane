#!/usr/bin/env bash
set -euo pipefail
# omnilane runner: Grok Build CLI
# Usage: run-grok.sh MODE WORKDIR MODEL EFFORT PROMPT_FILE OUTPUT_FILE
# Explicit EFFORT is passed through Grok CLI's reasoning-effort selector.

source "$(dirname "${BASH_SOURCE[0]}")/../lib/common.sh"

MODE="$1"; WORKDIR="$2"; MODEL="$3"; EFFORT="$4"; PROMPT_FILE="$5"; OUTPUT_FILE="$6"
EFFORT_ARGS=()
case "$EFFORT" in
  low|medium|high|xhigh) EFFORT_ARGS=(--reasoning-effort "$EFFORT") ;;
  -|"") ;; # Unspecified effort has no scored runtime mapping.
  *) echo "omnilane: invalid Grok reasoning effort '$EFFORT'" >&2; exit 2 ;;
esac

GROK_BIN="${GROK_BIN:-grok}"
RUN_TIMEOUT="${OMNILANE_TIMEOUT:-600}"
MAX_ATTEMPTS="${OMNILANE_GROK_MAX_ATTEMPTS:-5}"
[[ "$MAX_ATTEMPTS" =~ ^([1-9]|1[0-9]|20)$ ]] || {
  echo "omnilane: invalid OMNILANE_GROK_MAX_ATTEMPTS (want 1..20)" >&2
  exit 2
}

THREAD_MODE="${OMNILANE_THREAD_MODE:-}"
THREAD_ID="${OMNILANE_THREAD_ID:-}"
THREAD_ARGS=()
if [[ -n "$THREAD_MODE" || -n "$THREAD_ID" ]]; then
  [[ "$THREAD_ID" =~ ^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$ ]] || {
    echo "omnilane: invalid Grok thread session id" >&2
    exit 2
  }
  case "$THREAD_MODE" in
    new) THREAD_ARGS=(--session-id "$THREAD_ID") ;;
    resume) THREAD_ARGS=(--resume "$THREAD_ID") ;;
    *) echo "omnilane: invalid Grok thread mode" >&2; exit 2 ;;
  esac
fi

# Subscription OAuth path: an exhausted API key in env causes 403s.
unset XAI_API_KEY 2>/dev/null || true
# Grok Build treats a Claude Code plugin environment as its own: with
# CLAUDE_PLUGIN_ROOT set, `grok -p` ends at once with stopReason "cancelled",
# empty text and exit 0. A dispatch from a Claude Code session inherits it.
strip_caller_claude_env

PROMPT_FILE="$(worker_prompt_file "$PROMPT_FILE")"
truncate_payload "$PROMPT_FILE" 140000

MODE_ARGS=()
case "$MODE" in
  advise)
    # Native tool allowlisting plus deny rules form the read-only boundary.
    # Keep Bash visible so a requested mutation produces an actual policy
    # denial rather than mere model avoidance; deny wins over allow. Avoid the
    # filesystem sandbox here because it rejects a legitimate symlinked user
    # hooks root before provider startup.
    MODE_ARGS=(
      --permission-mode dontAsk
      # Hosted search uses strict internal IDs, unlike client-tool aliases.
      # Keep permission-rule class names below separate from tool selection.
      --tools 'Bash,Read,Glob,Grep,web_search,web_fetch'
      --allow Read --allow Glob --allow Grep --allow WebSearch --allow WebFetch
      --deny Bash --deny Edit --deny MCPTool
    )
    ;;
  work)
    # Grok child-network restriction is Linux-only. macOS work therefore
    # fails before provider startup instead of silently weakening policy.
    if [[ "$(uname -s)" == "Darwin" ]]; then
      if [[ "${OMNILANE_GROK_MACOS_WORK_UNCONFINED:-0}" == "1" ]]; then
        [[ -z "${OMNILANE_INBOX:-}" ]] || {
          echo 'omnilane: Grok macOS unconfined opt-in covers single-shot work only; --live ACP work is unsupported' >&2
          exit 2
        }
        MODE_ARGS=(--always-approve --sandbox off)
      else
      echo "omnilane: Grok work requires enforced agent-tool network isolation; Grok sandbox network isolation is unavailable on macOS (use explicit --mode sysops or another work-capable vendor)" >&2
      exit 2
      fi
    else
      MODE_ARGS=(--permission-mode acceptEdits --sandbox strict --disable-web-search)
    fi
    ;;
  sysops)
    MODE_ARGS=(--always-approve --sandbox off)
    ;;
  *)
    echo "omnilane: invalid Grok mode '$MODE'" >&2
    exit 2
    ;;
esac

LIVE_INBOX="${OMNILANE_INBOX:-}"
if [[ "$MODE" != "sysops" && -n "$LIVE_INBOX" ]]; then
  echo "omnilane: Grok $MODE live is unavailable because ACP exposes no enforceable restricted-mode policy; use single-shot $MODE or explicit --mode sysops" >&2
  exit 2
fi
if [[ -n "$LIVE_INBOX" && -p "$LIVE_INBOX" ]]; then
  if [[ ${#EFFORT_ARGS[@]} -gt 0 ]]; then
    echo "omnilane: explicit Grok reasoning effort is not verified for live ACP; use single-shot" >&2
    exit 2
  fi
  EVENTS_FILE="${OUTPUT_FILE}.events.jsonl"
  STDERR_FILE="${OUTPUT_FILE}.stderr.log"
  PROGRESS_FILE="${OUTPUT_FILE}.progress.log"
  SESSION_ID_FILE="${OUTPUT_FILE}.session-id"
  GROK_LIVE_RUNNER="$(dirname "${BASH_SOURCE[0]}")/run-grok-live.py"

  for path in "$EVENTS_FILE" "$STDERR_FILE" "$PROGRESS_FILE" "$SESSION_ID_FILE"; do
    if [[ -L "$path" || ( -e "$path" && ! -f "$path" ) ]]; then
      echo "omnilane: unsafe Grok live artifact path" >&2
      exit 125
    fi
  done
  command -v python3 >/dev/null 2>&1 || {
    echo "omnilane: Grok live mode requires python3" >&2
    exit 127
  }
  [[ -f "$GROK_LIVE_RUNNER" ]] || {
    echo "omnilane: Grok live runner missing" >&2
    exit 127
  }
  (umask 077; : > "$EVENTS_FILE"; : > "$STDERR_FILE")

  set +e
  (
    cd "$WORKDIR" || exit 127
    run_with_timeout "$RUN_TIMEOUT" env -u XAI_API_KEY \
      OMNILANE_DEPTH=1 \
      python3 "$GROK_LIVE_RUNNER" \
        --grok-bin "$GROK_BIN" \
        --cwd "$WORKDIR" \
        --model "$MODEL" \
        --mode "$MODE" \
        --inbox "$LIVE_INBOX" \
        --events "$EVENTS_FILE" \
        --output "$OUTPUT_FILE" \
        --progress "$PROGRESS_FILE" \
        --session-id-file "$SESSION_ID_FILE" \
        2> "$STDERR_FILE"
  )
  RC=$?
  set -e
  [[ -s "$STDERR_FILE" ]] || rm "$STDERR_FILE" 2>/dev/null || true
  exit "$RC"
fi

# Advise denies MCPTool, so another session's live context-mode MCP is not
# available to this agent. Give its readiness hook a private job scope instead
# of letting the hook redirect native WebFetch to an inaccessible MCP tool.
# This does not disable hooks: their security decisions still run normally.
if [[ "$MODE" == "advise" ]]; then
  if [[ -n "${CONTEXT_MODE_MCP_SENTINEL_DIR:-}" ]]; then
    echo "omnilane: Grok advise needs its own MCP readiness scope; conflicting CONTEXT_MODE_MCP_SENTINEL_DIR was left unchanged" >&2
    exit 2
  fi
  GROK_MCP_READINESS_DIR="$(umask 077; mktemp -d "${TMPDIR:-/tmp}/omnilane-grok-mcp.XXXXXX")" || {
    echo "omnilane: could not create private Grok MCP readiness scope" >&2
    exit 125
  }
  export CONTEXT_MODE_MCP_SENTINEL_DIR="$GROK_MCP_READINESS_DIR"
  # Remove only our empty leaf. Never remove foreign markers or a live server's
  # newly created state if a future Grok version starts an MCP there.
  release_grok_mcp_readiness_dir() {
    rmdir "$GROK_MCP_READINESS_DIR" 2>/dev/null ||
      echo "omnilane: retained nonempty Grok MCP readiness scope: $GROK_MCP_READINESS_DIR" >&2
  }
  omnilane_track_completion
  trap 'omnilane_exit_trap $? release_grok_mcp_readiness_dir' EXIT
fi

ARGS=(--cwd "$WORKDIR" --model "$MODEL"
      --no-memory --no-subagents --no-plan --no-alt-screen
      --output-format json --verbatim --prompt-file "$PROMPT_FILE")
[[ ${#EFFORT_ARGS[@]} -eq 0 ]] || ARGS+=("${EFFORT_ARGS[@]}")
[[ ${#THREAD_ARGS[@]} -eq 0 ]] || ARGS+=("${THREAD_ARGS[@]}")
ARGS+=("${MODE_ARGS[@]}")
# Web/X search stays ON by default for advise and sysops.
if [[ "$MODE" != "work" && "${OMNILANE_GROK_NO_WEB:-0}" == "1" ]]; then
  ARGS+=(--disable-web-search)
fi

# Grok intermittently emits empty output on large inputs; retry until it speaks.
RC=0; attempt=1; TIMED_OUT=0
while [[ "$attempt" -le "$MAX_ATTEMPTS" ]]; do
  # Grok can retry provider startup internally, so each attempt rechecks the
  # frozen decision.  In model-caller mode this also rejects Grok effort rows:
  # the current runner accepts EFFORT only for parity and discards it.
  aa_policy_gate grok "$MODEL" "$EFFORT" || exit $?
  private_job_files "${OUTPUT_FILE}.tmp" "${OUTPUT_FILE}.stderr.log"
  # An object kept by an earlier attempt must never be judged as this one's.
  rm -f "${OUTPUT_FILE}.result.json"
  set +e
  OMNILANE_DEPTH=1 run_with_timeout "$RUN_TIMEOUT" \
    "$GROK_BIN" "${ARGS[@]}" > "${OUTPUT_FILE}.tmp" 2> "${OUTPUT_FILE}.stderr.log"
  RC=$?
  set -e
  # The json object names the billed model for dispatch confirmation. Its text
  # becomes out.txt exactly as plain output would print it; the object is kept.
  python3 "$OMNILANE_REPO/scripts/lib/grok_json_output.py" \
    "${OUTPUT_FILE}.tmp" "${OUTPUT_FILE}.result.json" "$RC" || true
  # 125 is a reserved supervision/cleanup failure. Starting another attempt
  # could overlap a known escaped writer and reuse its output files. Treat even
  # a provider's own 125 conservatively as terminal; never guess it is retryable.
  if [[ "$RC" -eq 125 ]]; then
    echo "omnilane: grok exit 125 is not retryable; inspect cleanup evidence before retrying" >> "${OUTPUT_FILE}.stderr.log"
    break
  fi
  # A timed-out call is not an empty answer: GNU timeout exits 124, the
  # supervised watchdog and the perl alarm 142, a TERM 143. Json output is
  # printed only when a run ends, so a call stopped this way usually keeps no
  # partial answer, and running the same task again mostly times out again.
  case "$RC" in
    124|142|143)
      TIMED_OUT=1
      kept="no partial answer was kept"
      grep -q '[^[:space:]]' "${OUTPUT_FILE}.tmp" 2>/dev/null && kept="the partial answer Grok printed as it stopped is kept"
      what="timed out after ${RUN_TIMEOUT}s"
      [[ "$RC" -eq 143 ]] && what="was stopped"
      echo "omnilane: grok call $what (exit $RC); not retried. Json output is printed only when a run ends; $kept" >> "${OUTPUT_FILE}.stderr.log"
      break
      ;;
  esac
  grep -q '[^[:space:]]' "${OUTPUT_FILE}.tmp" 2>/dev/null && break
  # Usage-limit / auth errors will not heal on retry — surface them immediately.
  if grep -Eiq 'usage limit|rate limit|401|403|SuperGrok' "${OUTPUT_FILE}.stderr.log" 2>/dev/null; then
    break
  fi
  attempt=$((attempt + 1))
done

# Empty output after all retries is a failure, not a silent rc=0 success.
if [[ "$TIMED_OUT" -eq 0 ]] && ! grep -q '[^[:space:]]' "${OUTPUT_FILE}.tmp" 2>/dev/null; then
  completed_attempts="$attempt"
  [[ "$completed_attempts" -le "$MAX_ATTEMPTS" ]] || completed_attempts="$MAX_ATTEMPTS"
  echo "omnilane: grok produced no output after $completed_attempts attempts" >> "${OUTPUT_FILE}.stderr.log"
  [[ "$RC" -eq 0 ]] && RC=1
fi

[[ -f "${OUTPUT_FILE}.tmp" ]] && mv "${OUTPUT_FILE}.tmp" "$OUTPUT_FILE"
[[ -s "${OUTPUT_FILE}.stderr.log" ]] || rm "${OUTPUT_FILE}.stderr.log" 2>/dev/null || true
omnilane_mark_completed
exit "$RC"
