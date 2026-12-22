#!/usr/bin/env bash
set -euo pipefail
# A dispatch never belongs to the job it was started from: drop that job's
# markers before anything runs, so neither this controller nor an unsupervised
# worker can be stopped by the parent's cleanup. A supervised job gets its own.
if [[ -n "${OMNILANE_JOB_TOKEN:-}${OMNILANE_JOB_ID:-}" ]]; then
  exec env -u OMNILANE_JOB_TOKEN -u OMNILANE_JOB_ID -u OMNILANE_JOB_LEFTOVERS_FILE \
    -u OMNILANE_JOB_MARKER_HELPER "$BASH" "${BASH_SOURCE[0]}" "$@"
fi
# omnilane dispatch — one routing table, any harness.
#
# Usage:
#   dispatch.sh [--background] [--live|--single-shot] [--dry-run] [--thread NAME]
#               [--mode advise|work|sysops] [--workdir DIR]
#               [--vendor V] [--model M] [--effort E] [--timeout SECONDS]
#               [--job-timeout SECONDS] [--idle-timeout SECONDS] LANE "TASK TEXT"
#   dispatch.sh [--json] --list [--json]
#   dispatch.sh [--json] --explain LANE [--json]
#   dispatch.sh [--json] --validate [--json]
#
# TASK TEXT of "-" reads the task from stdin.
#
# A lane line may hold a fallback chain:
#   lane: vendor model effort | vendor model effort | off
# The first candidate whose vendor CLI exists on this machine wins, so the same
# table degrades gracefully for people with fewer subscriptions.
#
# The watchdog caps EACH CLI invocation, highest priority first:
#   --timeout SECONDS  >  OMNILANE_TIMEOUT_<LANE>  >  OMNILANE_TIMEOUT  >  600
# The per-lane knob is the lane upper-cased with "-" turned into "_"
# (hard-judgment -> OMNILANE_TIMEOUT_HARD_JUDGMENT), so it can live in local.sh.
# This is a per-call hang-guard, NOT a whole-job budget: a retrying vendor
# (grok, up to OMNILANE_GROK_MAX_ATTEMPTS) or the vote panel (voters x rounds)
# spawns several CLI calls, so total wall-clock can be a multiple of this value.
# A separate --job-timeout can cap lock wait plus all calls in this dispatch.

# Private goal capability must never reach runners or provider environments.
GOAL_INTENT_REF="${OMNILANE_GOAL_INTENT:-}"
DISPATCH_NO_RESUME_ENV="${OMNILANE_NO_RESUME:-0}"
unset OMNILANE_GOAL_INTENT
export -n GOAL_INTENT_REF
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
# shellcheck disable=SC1091
source "$OMNILANE_REPO/scripts/lib/grok-work.sh"
# Dispatch owns this decision; an inherited flag is never an opt-in.
export OMNILANE_GROK_MACOS_WORK_UNCONFINED=0
if grok_macos_work_enabled; then
  export OMNILANE_GROK_MACOS_WORK_UNCONFINED=1
fi
GROK_WORK_UNCONFINED=0
# Private configure diff input: used only by an explicit --list inspection.
# Consume it here so normal dispatch and its workers never inherit the switch.
LIST_DEFAULTS_ONLY="${OMNILANE_CONFIGURE_DEFAULTS_ONLY:-0}"
unset OMNILANE_CONFIGURE_DEFAULTS_ONLY
export -n LIST_DEFAULTS_ONLY
# Private configure set input: only explicit --validate reads this candidate.
# Keep the real HOME/local.sh, and never pass the input to normal workers.
VALIDATE_LOCAL_FILE="${OMNILANE_CONFIGURE_VALIDATE_FILE:-}"
unset OMNILANE_CONFIGURE_VALIDATE_FILE
export -n VALIDATE_LOCAL_FILE
# shellcheck disable=SC1091
source "$OMNILANE_REPO/scripts/lib/live-protocol.sh"
# shellcheck disable=SC1091
source "$OMNILANE_REPO/scripts/lib/quota-preflight.sh"

MODE="advise"; WORKDIR="$PWD"; BACKGROUND=0; DRY_RUN=0
NO_RESUME="${OMNILANE_NO_RESUME:-0}"
[[ "$DISPATCH_NO_RESUME_ENV" != "1" ]] || NO_RESUME=1
OVERRIDE_VENDOR=""; OVERRIDE_MODEL=""; OVERRIDE_EFFORT=""; OVERRIDE_TIMEOUT=""
OVERRIDE_JOB_TIMEOUT=""; OVERRIDE_IDLE_TIMEOUT=""; SESSION_REQUEST="auto"
THREAD_NAME=""; THREAD_MODE=""; THREAD_ID=""; THREAD_TURN=""; THREAD_CREATED=""
EXECUTOR="auto"; NATIVE_CONTEXT=""; RESOLVE_WITH_CONTEXT=0; INHERIT=0
SELECTED_EXECUTOR="cli"; EXECUTOR_REASON="no-native-context"
AA_POLICY_FILE="${OMNILANE_AA_POLICY_FILE:-$OMNILANE_REPO/config/aa-model-policy.json}"
AA_CALLER_CONTEXT="${OMNILANE_AA_CALLER_CONTEXT:-}"
AA_OPERATOR_ASSERTED_HUMAN="${OMNILANE_AA_OPERATOR_ASSERTED_HUMAN:-0}"
AA_TARGET_CONFIG=""; AA_POLICY_ACTIVE=0; AA_EXPLICIT_TARGET=0
AA_LAST_DECISION=""; AA_SELECTED_DECISION=""; AA_VOTE_PREFLIGHT=0
AUTO_REPIN_TRIED_VENDORS=""
CALLER_PINNED_OVERLAY_SHA256="${OMNILANE_AA_OVERLAY_SHA256:-}"

usage_error() {
  echo 'usage: dispatch.sh [--background] [--dry-run] [--thread NAME] [flags] LANE "TASK" | [--json] --list|--validate [--json] | [--json] --explain LANE [--json] | --help' >&2
  exit 2
}

print_usage() {
  cat <<'EOF'
usage: dispatch.sh [flags] LANE "TASK"
       dispatch.sh [--json] --list [--defaults] | --explain LANE | --validate
       dispatch.sh --help

Dispatch one task to the first available vendor CLI in LANE's fallback chain.
A TASK of "-" reads the task text from stdin.

flags:
  --thread NAME          continue a named thread (claude/codex/grok/gemini; single-shot)
  --live                    require a resident session (background only)
  --single-shot             force one-shot dispatch (background only)
  --idle-timeout SECONDS    close an idle live mailbox (default 900; 0 disables)
  --background           run in the background and print the JOB_ID
  --dry-run              print the fully resolved dispatch plan and stop
                         before any provider call or job state
  --executor auto|native|cli  caller-owned native handoff or legacy CLI
  --native-context FILE      explicit JSON capabilities; native is not a binary
  --inherit                  native worker on the caller's own model and effort; resolves no
                             lane target, needs --native-context with inherits_caller_runtime
  --caller-context FILE      exact model caller identity plus inherited ceiling
  --operator-asserted-human  explicit AA model-ceiling exemption; assertion only
  --aa-policy FILE           frozen AA policy registry (default: repo config)
  --transport-overlay FILE  host-local hashed request-selector contracts
  --target-config ID         pin one runtime-verified registry configuration
  --mode advise|work|sysops
                         advise (read-only, default), work (may edit files),
                         or sysops (vendor sandbox disabled, for service
                         operations like launchctl; supported by
                         codex, claude, grok, and gemini)
  --workdir DIR          working directory handed to the vendor CLI
  --vendor V             pin one configured vendor (codex|claude|grok|gemini|kimi|qwen|opencode|openrouter|deepseek|zai|mistral|groq|cerebras)
  --model M              override the routed model
  --effort E             override the routed effort
  --timeout SECONDS      cap each CLI call (default 600)
  --job-timeout SECONDS  cap the whole dispatch (lock wait plus all calls)
  --no-resume            compatibility flag; Codex never resumes automatically
                        (also OMNILANE_NO_RESUME=1; use jobs resume ID explicitly)
  --no-auto-repin        disable silent zero-request overlay re-pin on dispatch
                        (also OMNILANE_AUTO_REPIN=0)

read-only queries (no provider call, no job state; --json for one envelope):
  --list                 effective routing table (local overrides win; marked "# local")
  --list --defaults      shipped routing.yaml only, ignoring routing.local.yaml
  --explain LANE         candidate availability for one lane
  --validate             lint the effective routing table
  --help, -h             this help
EOF
}


# Run one read-only inspection command once, preserving its human output and
# exit status inside a stable JSON envelope. This avoids a second routing
# implementation drifting from the human CLI contract.
emit_json_inspection() {
  local command="$1" output rc ok=false first=1 line
  shift
  if output="$("$@" 2>&1)"; then rc=0; else rc=$?; fi
  [[ "$rc" -eq 0 ]] && ok=true
  printf '{"schema_version":1,"command":"%s","ok":%s,"exit_code":%d,"lines":[' \
    "$(json_escape "$command")" "$ok" "$rc"
  if [[ -n "$output" ]]; then
    while IFS= read -r line || [[ -n "$line" ]]; do
      [[ "$first" -eq 1 ]] || printf ','
      first=0
      printf '"%s"' "$(json_escape "$line")"
    done <<< "$output"
  fi
  printf ']}\n'
  exit "$rc"
}

thread_refuse() {
  local notice="$1"
  printf '%s\n' "$notice"
  printf '%s\n' "$notice" >&2
  exit 2
}

generate_thread_id() {
  local value=""
  if command -v uuidgen >/dev/null 2>&1; then
    value="$(uuidgen)" || return 1
  elif command -v python3 >/dev/null 2>&1; then
    value="$(python3 -c 'import uuid; print(uuid.uuid4())')" || return 1
  else
    return 1
  fi
  [[ "$value" =~ ^[A-Za-z0-9._:-]+$ && "${#value}" -le 256 ]] || return 1
  printf '%s\n' "$value"
}

extract_claude_result_session_id() {
  local events_path="$1"
  [[ -f "$events_path" && ! -L "$events_path" ]] || return 1
  perl -MJSON::PP -e '
    use strict;
    use warnings;
    my ($path) = @ARGV;
    open my $fh, "<", $path or die $!;
    my $last = "";
    while (my $line = <$fh>) {
      my $event = eval { decode_json($line) };
      next unless ref($event) eq "HASH" && ($event->{type} // "") eq "result";
      my $id = $event->{session_id};
      next if !defined($id) || ref($id) || $id !~ /\A[A-Za-z0-9._:-]{1,256}\z/;
      $last = $id;
    }
    exit 1 unless length($last);
    print $last;
  ' "$events_path" 2>/dev/null
}

extract_codex_result_session_id() {
  local events_path="$1"
  [[ -f "$events_path" && ! -L "$events_path" ]] || return 1
  perl -MJSON::PP -e '
    use strict;
    use warnings;
    my ($path) = @ARGV;
    open my $fh, "<", $path or die $!;
    my $last = "";
    while (my $line = <$fh>) {
      my $event = eval { decode_json($line) };
      next unless ref($event) eq "HASH";
      my $id = $event->{thread_id};
      next if !defined($id) || ref($id) || $id !~ /\A[A-Za-z0-9._:-]{1,256}\z/;
      $last = $id;
    }
    exit 1 unless length($last);
    print $last;
  ' "$events_path" 2>/dev/null
}

extract_grok_result_session_id() {
  local stderr_path="$1" fallback="$2" forked_id=""
  if [[ -f "$stderr_path" && ! -L "$stderr_path" ]] && grep -Eiq 'fork' "$stderr_path"; then
    forked_id="$(perl -ne '
      while (/([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})/g) {
        $last = $1;
      }
      END { exit 1 unless defined($last); print $last }
    ' "$stderr_path" 2>/dev/null)" || return 1
    printf '%s\n' "$forked_id"
    return 0
  fi
  [[ "$fallback" =~ ^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$ ]] || return 1
  printf '%s\n' "$fallback"
}

extract_gemini_result_session_id() {
  local result_path="$1"
  [[ -f "$result_path" && ! -L "$result_path" ]] || return 1
  perl -MJSON::PP -e '
    use strict;
    use warnings;
    my ($path) = @ARGV;
    open my $fh, "<", $path or die $!;
    local $/;
    my $result = decode_json(<$fh>);
    my $id = ref($result) eq "HASH" ? $result->{conversation_id} : undef;
    exit 1 if !defined($id) || ref($id) || $id !~ /\A[A-Za-z0-9._:-]{1,256}\z/;
    print $id;
  ' "$result_path" 2>/dev/null
}

append_thread_notice() {
  local notice="$1"
  printf '%s\n' "$notice" >&2
  printf '\n%s\n' "$notice" >> "$JOB_DIR/out.txt"
}

write_thread_state() {
  local returned_id="$1" final="$OMNILANE_HOME/threads/$THREAD_NAME.json"
  local tmp="$OMNILANE_HOME/threads/.$THREAD_NAME.tmp.$$-$RANDOM"
  local updated old_umask write_rc=0
  prepare_threads_store || return 1
  updated="$(date -u +%FT%TZ)" || return 1
  [[ -n "$THREAD_CREATED" ]] || THREAD_CREATED="$updated"
  old_umask="$(umask)"
  umask 077
  printf '{"name":"%s","vendor":"%s","model":"%s","effort":"%s","workdir":"%s","session_id":"%s","turns":%s,"last_job_id":"%s","created":"%s","updated":"%s"}\n' \
    "$(json_escape "$THREAD_NAME")" "$(json_escape "$VENDOR")" \
    "$(json_escape "$MODEL")" "$(json_escape "$EFFORT")" \
    "$(json_escape "$WORKDIR")" "$(json_escape "$returned_id")" \
    "$THREAD_TURN" "$(json_escape "$JOB_ID")" \
    "$(json_escape "$THREAD_CREATED")" "$(json_escape "$updated")" \
    > "$tmp" || write_rc=$?
  if [[ "$write_rc" -eq 0 ]]; then
    chmod 600 "$tmp" || write_rc=$?
  fi
  if [[ "$write_rc" -eq 0 ]]; then
    mv "$tmp" "$final" || write_rc=$?
  fi
  umask "$old_umask"
  rm "$tmp" 2>/dev/null || true
  return "$write_rc"
}

update_thread_state() {
  local returned_id notice original_id="$THREAD_ID"
  case "$VENDOR" in
    claude)
      returned_id="$(extract_claude_result_session_id "$JOB_DIR/out.txt.events.jsonl")"
      ;;
    codex)
      returned_id="$(extract_codex_result_session_id "$JOB_DIR/out.txt.progress.log")"
      ;;
    grok)
      returned_id="$(extract_grok_result_session_id "$JOB_DIR/out.txt.stderr.log" "$THREAD_ID")"
      ;;
    gemini)
      returned_id="$(extract_gemini_result_session_id "$JOB_DIR/out.txt.result.json")"
      ;;
    *)
      return 1
      ;;
  esac || {
    append_thread_notice "omnilane: thread $THREAD_NAME did not return a resumable $VENDOR session id"
    return 1
  }
  if [[ "$returned_id" != "$THREAD_ID" && "$THREAD_ID" != "pending" ]]; then
    notice="omnilane: thread $THREAD_NAME: $VENDOR returned a different session id ($THREAD_ID -> $returned_id)"
    append_thread_notice "$notice"
  fi
  write_thread_state "$returned_id" || {
    append_thread_notice "omnilane: thread $THREAD_NAME state could not be written"
    return 1
  }
  THREAD_ID="$returned_id"
  # Completes the pre-run "session pending" line on stdout; it is visibility,
  # not a notice, so it stays out of out.txt (which foreground mode cats).
  if [[ "$original_id" == "pending" ]]; then
    printf 'omnilane: thread %s turn %s (%s session %s, %s)\n' \
      "$THREAD_NAME" "$THREAD_TURN" "$VENDOR" "$THREAD_ID" "$THREAD_MODE"
  fi
}

print_dry_run_value() {
  printf '%s=' "$1"
  printf '%q\n' "$2"
}

print_dry_run_plan() {
  local background=no task_source=argument write_worktree=no job_timeout=disabled
  [[ "$BACKGROUND" -eq 1 ]] && background=yes
  [[ "$TASK" == "-" ]] && task_source=stdin
  [[ "$MODE" == "work" || "$MODE" == "sysops" ]] && write_worktree=yes
  [[ -n "$JOB_TIMEOUT" ]] && job_timeout="$JOB_TIMEOUT"
  printf 'dry_run=yes\n'
  [[ "$GROK_WORK_UNCONFINED" -eq 0 ]] || grok_work_notice
  print_dry_run_value lane "$LANE"
  print_dry_run_value vendor "$VENDOR"
  print_dry_run_value model "$MODEL"
  print_dry_run_value effort "$EFFORT"
  print_dry_run_value executor "$SELECTED_EXECUTOR"
  print_dry_run_value executor_reason "$EXECUTOR_REASON"
  printf 'aa_policy=%s\n' "$AA_SELECTED_DECISION"
  [[ -z "$QUOTA_DECISION" ]] || printf 'quota_preflight=%s\n' "$QUOTA_DECISION"
  print_dry_run_value mode "$MODE"
  print_dry_run_value workdir "$WORKDIR"
  printf 'timeout=%s\n' "$TIMEOUT"
  printf 'job_timeout=%s\n' "$job_timeout"
  printf 'idle_timeout=%s\n' "$IDLE_TIMEOUT"
  print_dry_run_value session_mode "$SESSION_MODE"
  printf 'candidate=%s/%s\n' "$RESOLVED_IDX" "$RESOLVED_TOTAL"
  if [[ -n "$THREAD_NAME" ]]; then
    print_dry_run_value thread "$THREAD_NAME"
    print_dry_run_value thread_mode "$THREAD_MODE"
    print_dry_run_value thread_session "$THREAD_ID"
    print_dry_run_value thread_turn "$THREAD_TURN"
  fi
  printf 'background=%s\n' "$background"
  printf 'task_source=%s\n' "$task_source"
  printf 'provider_invoked=no\n'
  printf 'job_state_created=no\n'
  printf 'would_invoke_provider=yes\n'
  printf 'would_create_job=yes\n'
  printf 'would_write_worktree=%s\n' "$write_worktree"
}

raw_lane_line() { # LANE -> chain text (comments stripped); local file wins
  local lane="$1" f line
  for f in "$OMNILANE_HOME/routing.local.yaml" "$OMNILANE_REPO/routing.yaml"; do
    [[ -f "$f" ]] || continue
    line="$(grep -E "^${lane}:" "$f" | head -1 | sed 's/#.*$//' | cut -d: -f2-)" || true
    [[ -n "${line// /}" ]] && { printf '%s\n' "$line"; return 0; }
  done
  return 1
}

# Split one routing segment without invoking the shell. Double quotes group a
# model containing spaces; every other character is literal data.
parse_lane_segment() {
  local input="$1" token="" ch i in_quote=0 have_token=0
  PARSED_FIELDS=()
  for ((i = 0; i < ${#input}; i++)); do
    ch="${input:i:1}"
    case "$ch" in
      '"')
        if [[ "$in_quote" -eq 1 ]]; then in_quote=0; else in_quote=1; fi
        have_token=1
        ;;
      ' '|$'\t')
        if [[ "$in_quote" -eq 1 ]]; then
          token="$token$ch"
        elif [[ "$have_token" -eq 1 ]]; then
          PARSED_FIELDS+=("$token"); token=""; have_token=0
        fi
        ;;
      *) token="$token$ch"; have_token=1 ;;
    esac
  done
  [[ "$in_quote" -eq 0 ]] || return 1
  [[ "$have_token" -eq 1 ]] && PARSED_FIELDS+=("$token")
  [[ ${#PARSED_FIELDS[@]} -gt 0 ]]
}

routing_candidate_available() {
  local vendor="$1" model="${2:-}" script
  if [[ "$vendor" == "exec" ]]; then
    script="$(expand_home_path "$model")"
    [[ -n "$script" && -f "$script" && -x "$script" ]]
  else
    vendor_available "$vendor"
  fi
}

chain_is_disabled() {
  # True when every candidate of the chain is "off": the lane is switched off,
  # which is different from a lane whose real candidates are all unreachable.
  local chain="$1" seg first found=0
  local IFS='|'
  for seg in $chain; do
    first="$(printf '%s' "$seg" | awk '{print $1}')"
    [[ -n "$first" ]] || continue
    [[ "$first" == "off" ]] || return 1
    found=1
  done
  [[ "$found" -eq 1 ]]
}

aa_print_refusal() {
  # Refusal JSON on stderr, with the lanes this caller can still reach appended,
  # then one summary line a commander can paste into a report as evidence.
  local helper="$OMNILANE_REPO/scripts/lib/aa_lanes.py" refusal="$AA_LAST_DECISION"
  if [[ -n "$AA_LAST_DECISION" && -r "$helper" ]] && command -v python3 >/dev/null 2>&1; then
    refusal="$(printf '%s\n' "$AA_LAST_DECISION" | python3 "$helper" --registry "$AA_POLICY_FILE" --lane "${LANE:-}" \
      --routing "$OMNILANE_HOME/routing.local.yaml" --routing "$OMNILANE_REPO/routing.yaml")" \
      || refusal="$AA_LAST_DECISION"
  fi
  if [[ "${OMNILANE_REFUSAL_JSON_ONLY:-0}" != "1" ]]; then
    printf '%s\n' "$refusal" | python3 "$OMNILANE_REPO/scripts/lib/refusal_evidence.py" \
      --human-only --headline "${1:-}" || true
  fi
  printf '%s\n' "$refusal" >&2
  if [[ -n "${OMNILANE_AA_CALLER_DIAGNOSTIC:-}" ]]; then
    # The readable hint supplements whoami's exact failure, never replaces it.
    printf '%s\n' "$OMNILANE_AA_CALLER_DIAGNOSTIC" >&2
  fi
  REFUSAL_EVIDENCE=""
  if [[ -n "$refusal" ]] && command -v python3 >/dev/null 2>&1; then
    REFUSAL_EVIDENCE="$(printf '%s\n' "$refusal" | python3 "$OMNILANE_REPO/scripts/lib/refusal_evidence.py" \
      --home "$OMNILANE_HOME" --lane "${LANE:-}" --headline "${1:-}")" || REFUSAL_EVIDENCE=""
  fi
}

explain_missing_clis() {
  # "Finish first-time setup" is the wrong advice when nothing in this lane is
  # installed. Only the explanation changes; the decision and its code stay.
  local seg vendor binary names="" segments=() fields=()
  IFS='|' read -ra segments <<< "$1"
  for seg in ${segments[@]+"${segments[@]}"}; do
    read -ra fields <<< "$seg"
    vendor="${fields[0]:-}"
    [[ -n "$vendor" && "$vendor" != "off" ]] || continue
    ! vendor_available "$vendor" || return 0
    binary="$(vendor_bin "$vendor")"; binary="${binary##*/}"
    [[ -n "$binary" ]] || binary="$vendor"
    [[ ", $names, " == *", $binary, "* ]] || names="${names:+$names, }$binary"
  done
  [[ -n "$names" ]] || return 0
  AA_LAST_DECISION="$(python3 -c '
import json, sys
decision = json.loads(sys.argv[1])
if decision.get("code") == "runtime-mapping-unverified":
    names = sys.argv[2]
    reason = f"none of the CLIs this lane can use is installed ({names})"
    decision.update(
        reason=reason,
        message=f"{reason}. Install one and sign in, or pick a lane that your CLIs serve: omnilane list.",
        message_zh_tw=f"這個車道能用的 CLI 都沒有安裝（{names}）。請先安裝其中一個並登入，或用 omnilane list 改選你的 CLI 能跑的車道。",
        next_command="omnilane list", requires_gui_session=False)
print(json.dumps(decision, ensure_ascii=False, separators=(",", ":")))
' "$AA_LAST_DECISION" "$names" 2>/dev/null || printf '%s' "$AA_LAST_DECISION")"
}

inherit_fallback() {
  # A lane refused only because no caller identity was readable becomes the
  # caller's own sub-agent (the --inherit handoff) when the caller already gave a
  # capability file that names its model. Nothing here names a model for it: an
  # inherited worker must know whose runtime it inherits, and completion is
  # checked against that statement. Returns when no fallback applies.
  local code blocked=()
  code="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1]).get("code", ""))' "$AA_LAST_DECISION" 2>/dev/null || true)"
  [[ "$code" == "missing-caller-context" && "${OMNILANE_INHERIT_FALLBACK:-0}" != "1" ]] || return 0
  [[ "$EXECUTOR" != "cli" ]] || blocked+=("--executor cli")
  [[ "$AA_EXPLICIT_TARGET" -eq 0 ]] || blocked+=("an explicit --vendor/--model/--effort target")
  [[ "$BACKGROUND" -eq 0 ]] || blocked+=("--background")
  [[ "$SESSION_REQUEST" != "live" ]] || blocked+=("--live")
  [[ -z "$THREAD_NAME" ]] || blocked+=("--thread")
  [[ "$MODE" != "sysops" ]] || blocked+=("--mode sysops")
  [[ -z "$OVERRIDE_JOB_TIMEOUT$OVERRIDE_IDLE_TIMEOUT" ]] || blocked+=("--job-timeout/--idle-timeout")
  local host_file="" resolved
  if [[ -n "$NATIVE_CONTEXT" ]]; then
    python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); sys.exit(0 if c.get("inherits_caller_runtime") is True and c.get("current_model") else 1)' "$NATIVE_CONTEXT" 2>/dev/null \
      || blocked+=("the --native-context file does not state inherits_caller_runtime and current_model")
  elif [[ "${#blocked[@]}" -eq 0 ]]; then
    # No file from the caller: the host's own file for this harness, written from a
    # terminal by `omnilane native-context --install`. Only checked here; native.py
    # rebuilds it in memory for this call's workdir and mode, so nothing is written.
    if resolved="$(python3 "$OMNILANE_REPO/scripts/lib/native_context.py" --resolve-host \
        --workdir "$WORKDIR" --mode "$MODE" 2>&1)"; then
      host_file="$resolved"
    else
      blocked+=("no --native-context, and ${resolved#omnilane: }")
    fi
  else
    blocked+=("no --native-context")
  fi
  if [[ "${#blocked[@]}" -gt 0 ]]; then
    local joined; joined="$(IFS=';'; printf '%s' "${blocked[*]}")"
    echo "omnilane: no fallback to your own sub-agent (${joined//;/; }). With a sub-agent tool that runs your own model: run \`omnilane native-context --install\` from a terminal, or omnilane native-context --vendor VENDOR --model MODEL --inherits-caller-runtime --workdir \"$WORKDIR\" and repeat with --native-context FILE" >&2
    return 0
  fi
  [[ -z "$host_file" ]] || echo "omnilane: using the host capability file $host_file (the model this harness is configured to start with; a session started with --model or switched since may run another, and its completion then fails)" >&2
  echo "omnilane: caller identity unreadable; falling back to --inherit: your own sub-agent on your own runtime. It does not satisfy lane '$LANE'; report it as your own sub-agent's work, not the lane's." >&2
  OMNILANE_INHERIT_FALLBACK=1 OMNILANE_INHERIT_FALLBACK_REFUSAL="$REFUSAL_EVIDENCE" \
    OMNILANE_INHERIT_FALLBACK_HOST_FILE="$host_file" \
    exec bash "$OMNILANE_REPO/scripts/dispatch.sh" --inherit "${ORIGINAL_ARGS[@]}"
}

aa_policy_decide() {
  # vendor model effort [target-config] -> structured JSON in AA_LAST_DECISION
  local vendor="$1" model="$2" effort="$3" target_config="${4:-}" rc=0
  local args=(--registry "$AA_POLICY_FILE" --vendor "$vendor" --model "$model" --effort "$effort")
  args+=(--runtime-executable "$(command -v "$(vendor_bin "$vendor")" || true)")
  [[ -z "$target_config" ]] || args+=(--target-config "$target_config")
  if [[ "$AA_OPERATOR_ASSERTED_HUMAN" == "1" ]]; then
    args+=(--operator-asserted-human)
  elif [[ -n "$AA_CALLER_CONTEXT" ]]; then
    args+=(--caller-context "$AA_CALLER_CONTEXT")
  fi
  AA_LAST_DECISION="$(python3 "$OMNILANE_REPO/scripts/lib/aa_policy.py" "${args[@]}")" || rc=$?
  if [[ "$rc" -ne 0 && "$DRY_RUN" -eq 0 && "${JSON_INSPECTION:-0}" -eq 0 && "${OMNILANE_AUTO_REPIN:-1}" != "0" ]] &&
     [[ -n "${OMNILANE_AA_TRANSPORT_OVERLAY:-}" && -z "$CALLER_PINNED_OVERLAY_SHA256" ]] &&
     [[ " $AUTO_REPIN_TRIED_VENDORS " != *" $vendor "* ]] &&
     python3 -c 'import json,sys; sys.exit(0 if json.loads(sys.argv[1]).get("code") in ("unknown-target-runtime","runtime-mapping-unverified") else 1)' "$AA_LAST_DECISION" 2>/dev/null; then
    AUTO_REPIN_TRIED_VENDORS="$AUTO_REPIN_TRIED_VENDORS $vendor"
    if env -u OMNILANE_AA_OVERLAY_SHA256 python3 "$OMNILANE_REPO/scripts/lib/auto_repin.py" --vendor "$vendor" --overlay "$OMNILANE_AA_TRANSPORT_OVERLAY"; then
      OMNILANE_AA_OVERLAY_SHA256="$(file_sha256 "$OMNILANE_AA_TRANSPORT_OVERLAY")"
      export OMNILANE_AA_OVERLAY_SHA256
      rc=0
      AA_LAST_DECISION="$(python3 "$OMNILANE_REPO/scripts/lib/aa_policy.py" "${args[@]}")" || rc=$?
    fi
  fi
  return "$rc"
}

aa_vote_child_spec() {
  case "$1" in
    codex) printf 'gpt-6-astra\txhigh\n' ;;
    claude) printf 'claude-fable-5-2\tlow\n' ;;
    gemini) printf 'gemini-3.8-flash-medium\t-\n' ;;
    grok) printf 'grok-4.7\thigh\n' ;;
    *) return 1 ;;
  esac
}

aa_policy_candidate_allowed() {
  local vendor="$1" model="$2" effort="$3" voter spec child_model child_effort
  local voters=()
  AA_VOTE_PREFLIGHT=0
  if [[ "$vendor" != "vote" ]]; then
    aa_policy_decide "$vendor" "$model" "$effort" "$AA_TARGET_CONFIG"
    return $?
  fi
  [[ -z "$AA_TARGET_CONFIG" ]] || {
    AA_LAST_DECISION='{"schema_version":1,"allowed":false,"code":"vote-target-config-invalid","message":"--target-config cannot identify an entire vote panel"}'
    return 3
  }
  IFS=',' read -ra voters <<< "$model"
  for voter in ${voters[@]+"${voters[@]}"}; do
    spec="$(aa_vote_child_spec "$voter")" || {
      AA_LAST_DECISION='{"schema_version":1,"allowed":false,"code":"unknown-vote-child","message":"vote panel contains an unknown child"}'
      return 3
    }
    child_model="${spec%%$'\t'*}"; child_effort="${spec##*$'\t'}"
    aa_policy_decide "$voter" "$child_model" "$child_effort" || return $?
  done
  AA_VOTE_PREFLIGHT=1
  return 0
}

aa_decision_skippable() {
  # Succeeds, printing why, only for a refusal a vendor pin may pass over: the
  # explicitly listed transport-proof failures or the caller ceiling.
  # aa_policy also uses target-transport for encoded-effort-conflict and
  # ambiguous-runtime-mapping: neither is a missing-proof fallback.
  # Unknown codes fail closed; each later row must still pass the ceiling.
  python3 -c 'import json,sys
d = json.loads(sys.argv[1])
gate, code = d.get("failed_gate"), d.get("code", "")
if d.get("allowed") is not False:
    sys.exit(1)
if gate == "target-transport" and code in {
    "runtime-mapping-unverified", "unknown-target-runtime", "selector-pending-recheck",
    "runtime-executable-changed", "runtime-effort-discarded",
}:
    print(f"no transport proof on this host ({code})")
elif gate == "downward-ceiling" and code == "target-above-effective-ceiling":
    print("score %s is above the caller ceiling %s (%s)"
          % (d.get("target_score"), d.get("effective_ceiling"), code))
else:
    sys.exit(1)' "$1" 2>/dev/null
}

# Pick the first candidate whose vendor CLI is present ("off" always matches).
# Sets RESOLVED_SPEC / RESOLVED_FIELDS / RESOLVED_IDX / RESOLVED_TOTAL.
resolve_chain() {
  local chain="$1" requested_vendor="${2:-}" seg i=0 vendor model effort considered=0
  local first_refusal="" skip_reason="" skip_note="" skip_notes=""
  RESOLVED_SPEC=""; RESOLVED_IDX=0; RESOLVED_TOTAL=0; RESOLVED_FIELDS=()
  local SEGS=() F=()
  IFS='|' read -ra SEGS <<< "$chain"
  RESOLVED_TOTAL="${#SEGS[@]}"
  # ${SEGS[@]} on an empty chain is an unbound-variable error under set -u on
  # Bash 3.2 and would abort --list mid-table; the guard makes it iterate zero
  # times instead.
  for seg in ${SEGS[@]+"${SEGS[@]}"}; do
    i=$((i + 1))
    [[ -n "${seg// /}" ]] || continue
    parse_lane_segment "$seg" || {
      echo "omnilane: malformed quoted routing segment: $seg" >&2
      return 2
    }
    F=("${PARSED_FIELDS[@]}")
    vendor="${F[0]:-}"
    model="${OVERRIDE_MODEL:-${F[1]:-}}"
    effort="${OVERRIDE_EFFORT:-${F[2]:-}}"
    if [[ -n "$QUOTA_EXCLUDED_VENDOR" && "$vendor" == "$QUOTA_EXCLUDED_VENDOR" ]]; then
      continue
    fi
    if [[ -n "$requested_vendor" ]]; then
      [[ "$vendor" == "$requested_vendor" ]] || continue
      considered=1
      if [[ "$AA_POLICY_ACTIVE" -eq 1 ]] &&
         ! aa_policy_candidate_allowed "$vendor" "$model" "$effort"; then
        # A vendor pin falls back within its vendor the way an unpinned lane falls
        # back across vendors: a row this host has no proof for, or one above the
        # caller's ceiling, must not refuse while a later row of the same vendor
        # is usable. An explicit --model or --target-config names one row, and any
        # other gate still refuses here.
        if [[ -z "$OVERRIDE_MODEL" && -z "$AA_TARGET_CONFIG" ]] &&
           skip_reason="$(aa_decision_skippable "$AA_LAST_DECISION")"; then
          [[ -n "$first_refusal" ]] || first_refusal="$AA_LAST_DECISION"
          skip_note="omnilane: --vendor $vendor: skipped candidate $i ($vendor $model ${effort:--}): $skip_reason; trying the lane's next $vendor row"
          # A JSON-only refusal must keep its shape, so hold the notes until a row is selected.
          if [[ "${OMNILANE_REFUSAL_JSON_ONLY:-0}" == "1" ]]; then
            skip_notes+="$skip_note"$'\n'
          else
            echo "$skip_note" >&2
          fi
          continue
        fi
        return 6
      fi
      [[ -z "$skip_notes" ]] || printf '%s' "$skip_notes" >&2
      RESOLVED_SPEC="$seg"; RESOLVED_FIELDS=("${F[@]}"); RESOLVED_IDX="$i"
      AA_SELECTED_DECISION="$AA_LAST_DECISION"
      if [[ "$RESOLVE_WITH_CONTEXT" -eq 1 ]] || routing_candidate_available "$vendor" "$model"; then return 0; fi
      return 4
    fi
    if [[ "$AA_EXPLICIT_TARGET" -eq 1 && "$considered" -eq 1 ]]; then
      return 6
    fi
    considered=1
    if [[ "$AA_POLICY_ACTIVE" -eq 1 ]] &&
       ! aa_policy_candidate_allowed "$vendor" "$model" "$effort"; then
      [[ "$AA_EXPLICIT_TARGET" -eq 1 ]] && return 6
      continue
    fi
    # The mode capability check belongs with candidate eligibility, not selection.
    if [[ "$vendor" != "grok" || "$MODE" != "work" || "$OMNILANE_GROK_MACOS_WORK_UNCONFINED" == "1" || "$(uname -s)" != "Darwin" ]] &&
       { [[ "$RESOLVE_WITH_CONTEXT" -eq 1 || "$vendor" == "off" ]] || routing_candidate_available "$vendor" "$model"; }; then
      RESOLVED_SPEC="$seg"; RESOLVED_FIELDS=("${F[@]}")
      if [[ -n "$QUOTA_EXCLUDED_VENDOR" ]] && ! quota_candidate_capable "$vendor" "$model" "$effort"; then
        continue
      fi
      AA_SELECTED_DECISION="$AA_LAST_DECISION"
      RESOLVED_IDX="$i"; return 0
    fi
    [[ "$AA_EXPLICIT_TARGET" -eq 1 ]] && return 4
  done
  if [[ -n "$first_refusal" ]]; then
    AA_LAST_DECISION="$first_refusal"
    return 6
  fi
  [[ -n "$requested_vendor" ]] && return 5
  return 1
}

print_effective_routing() {
  grok_work_option_status
  local defaults_only="${1:-0}" seen=" " f line lane chain spec note origin
  for f in "$OMNILANE_HOME/routing.local.yaml" "$OMNILANE_REPO/routing.yaml"; do
    [[ "$defaults_only" == "1" && "$f" == "$OMNILANE_HOME/routing.local.yaml" ]] && continue
    [[ -f "$f" ]] || continue
    while IFS= read -r line; do
      [[ "$line" =~ ^([a-z][a-z0-9-]*): ]] || continue
      lane="${BASH_REMATCH[1]}"
      [[ "$seen" == *" $lane "* ]] && continue
      seen="$seen$lane "
      chain="${line%%#*}"; chain="${chain#*:}"
      # Lanes taken from routing.local.yaml say so; shipped lanes print as before.
      origin=""
      [[ "$f" == "$OMNILANE_HOME/routing.local.yaml" ]] && origin="local"
      if resolve_chain "$chain"; then
        spec="$(printf '%s' "$RESOLVED_SPEC" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
        note=""
        [[ -n "$origin" ]] && note="   # $origin"
        if [[ "$RESOLVED_IDX" -gt 1 ]]; then
          if [[ -n "$note" ]]; then
            note="$note, fallback ($RESOLVED_IDX/$RESOLVED_TOTAL)"
          else
            note="   # fallback ($RESOLVED_IDX/$RESOLVED_TOTAL)"
          fi
        fi
        printf '%-17s%s%s\n' "$lane:" "$spec" "$note"
      else
        printf '%-17s%s%s\n' "$lane:" "unavailable   # no vendor CLI found in chain" "${origin:+ ($origin)}"
      fi
    done < "$f"
  done
}

explain_lane() {
  local lane="$1" chain seg i=0 total selected=0 vendor model effort status
  local available=0
  local SEGS=() F=()
  [[ "$lane" =~ ^[a-z][a-z0-9-]*$ ]] || {
    echo "omnilane: invalid lane name" >&2
    return 2
  }
  chain="$(raw_lane_line "$lane")" || {
    echo "omnilane: unknown lane '$lane' (try --list)" >&2
    return 2
  }
  IFS='|' read -ra SEGS <<< "$chain"
  total="${#SEGS[@]}"
  printf 'lane: %s\n' "$lane"
  for seg in "${SEGS[@]}"; do
    i=$((i + 1))
    [[ -n "${seg// /}" ]] || continue
    parse_lane_segment "$seg" || {
      echo "omnilane: malformed quoted routing segment: $seg" >&2
      return 2
    }
    F=("${PARSED_FIELDS[@]}")
    vendor="${F[0]:-}"
    model="${F[1]:--}"
    effort="${F[2]:--}"
    available=0
    status="unavailable"
    if [[ "$vendor" == "off" ]]; then
      available=1
      status="available-disabled"
    elif routing_candidate_available "$vendor" "$model"; then
      available=1
      status="available"
    fi
    if [[ "$available" -eq 1 && "$selected" -eq 0 ]]; then
      selected="$i"
      if [[ "$vendor" == "off" ]]; then status="selected-disabled"; else status="selected"; fi
    elif [[ "$available" -eq 1 ]]; then
      status="available-not-selected"
    fi
    printf 'candidate %d: vendor=%s model=%s effort=%s status=%s\n' \
      "$i" "$vendor" "$model" "$effort" "$status"
  done
  if [[ "$selected" -gt 0 ]]; then
    printf 'decision: candidate %d/%d\n' "$selected" "$total"
    return 0
  fi
  printf 'decision: unavailable\n'
  return 4
}

# One HINT line after an inexact-model FAIL or an unregistered-model WARN: the
# closest registry names for that vendor and where valid selectors are listed.
# `configure set` relays it. For an unregistered name the hint is printed only
# when something close exists (a likely typo); a genuinely new model has none.
model_name_hint() {
  local lane="$1" vendor="$2" model="$3" class="$4" closest
  closest="$(python3 -B "$OMNILANE_REPO/scripts/lib/aa_model_names.py" --registry "$AA_POLICY_FILE" \
    --suggest "$vendor" "$model" 2>/dev/null)" || closest=""
  if [[ "$class" == inexact ]]; then
    printf 'HINT %s use the full %s model selector%s; see '"'"'omnilane list --defaults'"'"'; refused for model callers; a human operator can dispatch it with --operator-asserted-human\n' \
      "$lane" "$vendor" "${closest:+ (closest: $closest)}"
  elif [[ -n "$closest" ]]; then
    printf 'HINT %s if this is a typo, the closest %s model selectors are: %s; see '"'"'omnilane list --defaults'"'"'\n' \
      "$lane" "$vendor" "$closest"
  fi
}

validate_routing() {
  local local_file="${1:-$OMNILANE_HOME/routing.local.yaml}"
  local effective_seen=" " file_seen f line content lane chain seg vendor
  local line_no i total selected lane_invalid invalid=0 unreachable=0
  local SEGS=() F=()
  # Model names the AA registry knows, as " vendor/model " words, and the
  # names it refuses (catalog aliases and bare models that have an exact
  # selector; aa_model_names.py decides the classes). Model callers are refused
  # every other name for these vendors (unknown-model-name); a human operator
  # can still dispatch it, so an unregistered name is a WARN, not a FAIL.
  local aa_known=" " aa_refused=" " aa_vendors=" " aa_entry aa_names aa_refused_names
  if aa_names="$(python3 -B "$OMNILANE_REPO/scripts/lib/aa_model_names.py" --registry "$AA_POLICY_FILE")" &&
     aa_refused_names="$(python3 -B "$OMNILANE_REPO/scripts/lib/aa_model_names.py" --registry "$AA_POLICY_FILE" --refused)"; then
    while IFS= read -r aa_entry; do
      [[ -n "$aa_entry" ]] || continue
      aa_known="$aa_known$aa_entry "
      [[ "$aa_vendors" == *" ${aa_entry%%/*} "* ]] || aa_vendors="$aa_vendors${aa_entry%%/*} "
    done <<< "$aa_names"
    while IFS= read -r aa_entry; do
      [[ -n "$aa_entry" ]] && aa_refused="$aa_refused$aa_entry "
    done <<< "$aa_refused_names"
  else
    printf 'FAIL aa-registry unreadable\n'
    invalid=$((invalid + 1))
  fi
  for f in "$local_file" "$OMNILANE_REPO/routing.yaml"; do
    [[ -f "$f" ]] || continue
    file_seen=" "
    line_no=0
    while IFS= read -r line || [[ -n "$line" ]]; do
      line_no=$((line_no + 1))
      content="${line%%#*}"
      [[ -n "${content//[[:space:]]/}" ]] || continue
      if [[ "$content" == option.grok-macos-work:* ]]; then
        if [[ "$f" != "$local_file" ]] || ! grok_macos_work_enabled "$f"; then
          printf 'FAIL option.grok-macos-work local-only-unconfined-required\n'
          invalid=$((invalid + 1))
        fi
        continue
      fi
      if ! [[ "$content" =~ ^([a-z][a-z0-9-]*):[[:space:]]*(.*)$ ]]; then
        printf 'FAIL line-%d invalid-line\n' "$line_no"
        invalid=$((invalid + 1))
        continue
      fi
      lane="${BASH_REMATCH[1]}"
      chain="${BASH_REMATCH[2]}"
      if [[ "$file_seen" == *" $lane "* ]]; then
        printf 'FAIL %s duplicate-lane\n' "$lane"
        invalid=$((invalid + 1))
        continue
      fi
      file_seen="$file_seen$lane "
      [[ "$effective_seen" == *" $lane "* ]] && continue
      effective_seen="$effective_seen$lane "
      IFS='|' read -ra SEGS <<< "$chain"
      total="${#SEGS[@]}"
      if [[ "$total" -eq 0 ]]; then
        printf 'FAIL %s empty-chain\n' "$lane"
        invalid=$((invalid + 1))
        continue
      fi
      selected=0
      lane_invalid=0
      i=0
      for seg in "${SEGS[@]}"; do
        i=$((i + 1))
        if [[ -z "${seg//[[:space:]]/}" ]]; then
          printf 'FAIL %s candidate=%d empty-segment\n' "$lane" "$i"
          lane_invalid=1
          break
        fi
        if ! parse_lane_segment "$seg"; then
          printf 'FAIL %s candidate=%d malformed-quotes\n' "$lane" "$i"
          lane_invalid=1
          break
        fi
        F=("${PARSED_FIELDS[@]}")
        vendor="${F[0]:-}"
        if [[ "$vendor" == "off" ]]; then
          if [[ "${#F[@]}" -ne 1 && "${#F[@]}" -ne 3 ]]; then
            printf 'FAIL %s candidate=%d field-count=%d\n' "$lane" "$i" "${#F[@]}"
            lane_invalid=1
            break
          fi
        elif [[ "${#F[@]}" -ne 3 ]]; then
          printf 'FAIL %s candidate=%d field-count=%d\n' "$lane" "$i" "${#F[@]}"
          lane_invalid=1
          break
        fi
        if ! [[ "$vendor" =~ ^(${OMNILANE_VENDOR_ALT}|off)$ ]]; then
          printf 'FAIL %s unknown-vendor=%s\n' "$lane" "$vendor"
          lane_invalid=1
          break
        fi
        if LC_ALL=C grep -q '[[:cntrl:]]' < <(printf '%s%s%s' "${F[0]}" "${F[1]:-}" "${F[2]:-}"); then
          printf 'FAIL %s candidate=%d control-character\n' "$lane" "$i"
          lane_invalid=1
          break
        fi
        if [[ "$vendor" != "off" && "$aa_vendors" == *" $vendor "* && "$aa_known" != *" $vendor/${F[1]} "* ]]; then
          if [[ "$aa_refused" == *" $vendor/${F[1]} "* ]]; then
            printf 'FAIL %s candidate=%d inexact-model=%s/%s\n' "$lane" "$i" "$vendor" "${F[1]}"
            model_name_hint "$lane" "$vendor" "${F[1]}" inexact
            lane_invalid=1
            break
          fi
          printf 'WARN %s candidate=%d unregistered-model=%s/%s (model callers will be refused; a human operator can dispatch it)\n' \
            "$lane" "$i" "$vendor" "${F[1]}"
          model_name_hint "$lane" "$vendor" "${F[1]}" unregistered
        fi
        if [[ "$selected" -eq 0 ]] && { [[ "$vendor" == "off" ]] || routing_candidate_available "$vendor" "${F[1]}"; }; then
          selected="$i"
        fi
      done
      if [[ "$lane_invalid" -eq 1 ]]; then
        invalid=$((invalid + 1))
      elif [[ "$selected" -eq 0 ]]; then
        printf 'WARN %s no-candidate-available\n' "$lane"
        unreachable=$((unreachable + 1))
      else
        parse_lane_segment "${SEGS[$((selected - 1))]}"
        printf 'PASS %s selected=%d/%d vendor=%s\n' \
          "$lane" "$selected" "$total" "${PARSED_FIELDS[0]}"
      fi
    done < "$f"
  done
  [[ "$invalid" -eq 0 ]] || return 2
  [[ "$unreachable" -eq 0 ]] || return 4
  return 0
}

# Inspection modes are deliberately parsed before dispatch flags. JSON may be
# placed before or after the inspection command, but can never decorate a real
# dispatch and therefore cannot accidentally create job state.
JSON_INSPECTION=0
if [[ "${1:-}" == "--json" ]]; then
  JSON_INSPECTION=1
  shift
  [[ $# -gt 0 ]] || usage_error
fi
# `--aa-policy FILE` may come before or after --validate, as it does for dispatch.
if [[ "${1:-}" == "--aa-policy" && "${3:-}" == "--validate" ]]; then
  [[ -n "${2:-}" ]] || usage_error
  AA_POLICY_FILE="$2"; shift 2
fi
case "${1:-}" in
  --help|-h)
    [[ "$JSON_INSPECTION" -eq 0 && $# -eq 1 ]] || usage_error
    print_usage
    exit 0 ;;
  --list)
    # Optional trailing flags, each at most once: --json, --defaults.
    shift
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --json)
          [[ "$JSON_INSPECTION" -eq 0 ]] || usage_error
          JSON_INSPECTION=1 ;;
        --defaults)
          [[ "${LIST_DEFAULTS_FLAG:-0}" -eq 0 ]] || usage_error
          LIST_DEFAULTS_FLAG=1
          LIST_DEFAULTS_ONLY=1 ;;
        *) usage_error ;;
      esac
      shift
    done
    if [[ "$JSON_INSPECTION" -eq 1 ]]; then
      emit_json_inspection list print_effective_routing "$LIST_DEFAULTS_ONLY"
    fi
    print_effective_routing "$LIST_DEFAULTS_ONLY"
    if [[ -n "${OMNILANE_AA_TRANSPORT_OVERLAY:-}" ]] && command -v python3 >/dev/null 2>&1; then
      python3 "$OMNILANE_REPO/scripts/lib/overlay_health.py" "$OMNILANE_REPO" --pending || true
    fi
    exit 0
    ;;
  --explain)
    [[ $# -ge 2 ]] || usage_error
    if [[ "${3:-}" == "--json" ]]; then
      [[ "$JSON_INSPECTION" -eq 0 && $# -eq 3 ]] || usage_error
      JSON_INSPECTION=1
    else
      [[ $# -eq 2 ]] || usage_error
    fi
    if [[ "$JSON_INSPECTION" -eq 1 ]]; then
      emit_json_inspection explain explain_lane "$2"
    fi
    explain_lane "$2"
    exit $?
    ;;
  --validate)
    if [[ "${2:-}" == "--aa-policy" ]]; then
      [[ -n "${3:-}" ]] || usage_error
      AA_POLICY_FILE="$3"; set -- "$1" "${@:4}"
    fi
    if [[ "${2:-}" == "--json" ]]; then
      [[ "$JSON_INSPECTION" -eq 0 && $# -eq 2 ]] || usage_error
      JSON_INSPECTION=1
    else
      [[ $# -eq 1 ]] || usage_error
    fi
    if [[ "$JSON_INSPECTION" -eq 1 ]]; then
      emit_json_inspection validate validate_routing "$VALIDATE_LOCAL_FILE"
    fi
    validate_routing "$VALIDATE_LOCAL_FILE"
    exit $?
    ;;
  *)
    [[ "$JSON_INSPECTION" -eq 0 ]] || usage_error
    ;;
esac

ORIGINAL_ARGS=("$@")
while [[ $# -gt 0 ]]; do
  case "$1" in
    --list|--explain|--validate|--json) usage_error ;;
    --background) BACKGROUND=1; shift ;;
    --no-resume) NO_RESUME=1; shift ;;
    --no-auto-repin) export OMNILANE_AUTO_REPIN=0; shift ;;
    --live)
      [[ "$SESSION_REQUEST" != "single-shot" ]] || {
        echo "omnilane: --live and --single-shot are mutually exclusive" >&2; exit 2
      }
      SESSION_REQUEST="live"; shift ;;
    --single-shot)
      [[ "$SESSION_REQUEST" != "live" ]] || {
        echo "omnilane: --live and --single-shot are mutually exclusive" >&2; exit 2
      }
      SESSION_REQUEST="single-shot"; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --inherit) INHERIT=1; shift ;;
    --operator-asserted-human)
      AA_OPERATOR_ASSERTED_HUMAN=1; shift ;;
    --mode|--workdir|--vendor|--model|--effort|--timeout|--job-timeout|--idle-timeout|--thread|--executor|--native-context|--caller-context|--aa-policy|--target-config|--transport-overlay)
      # Value-taking flags: a missing value must be a clean usage error (exit 2),
      # not a `set -u` "unbound variable" crash on $2.
      [[ $# -ge 2 ]] || { echo "omnilane: $1 needs a value" >&2; exit 2; }
      case "$1" in
        --mode) MODE="$2" ;;
        --workdir) WORKDIR="$2" ;;
        --vendor) OVERRIDE_VENDOR="$2" ;;
        --model) OVERRIDE_MODEL="$2" ;;
        --effort) OVERRIDE_EFFORT="$2" ;;
        --timeout) OVERRIDE_TIMEOUT="$2" ;;
        --job-timeout) OVERRIDE_JOB_TIMEOUT="$2" ;;
        --idle-timeout) OVERRIDE_IDLE_TIMEOUT="$2" ;;
        --thread) THREAD_NAME="$2" ;;
        --executor) EXECUTOR="$2" ;;
        --native-context)
          [[ -n "$2" ]] || { echo "omnilane: native context path is empty" >&2; exit 2; }
          NATIVE_CONTEXT="$2" ;;
        --caller-context) AA_CALLER_CONTEXT="$2" ;;
        --aa-policy) AA_POLICY_FILE="$2" ;;
        --target-config) AA_TARGET_CONFIG="$2" ;;
      --transport-overlay) export OMNILANE_AA_TRANSPORT_OVERLAY="$2" ;;
      esac
      shift 2 ;;
    -*) echo "omnilane: unknown flag" >&2; exit 2 ;;
    *) break ;;
  esac
done

[[ $# -ge 1 ]] || usage_error
[[ $# -ge 2 ]] || { echo "omnilane: missing task text (use - for stdin)" >&2; exit 2; }
[[ $# -eq 2 ]] || {
  echo 'omnilane: unexpected extra arguments; quote a multiword task' >&2
  exit 2
}
if [[ -n "$THREAD_NAME" ]] && ! omnilane_valid_thread_name "$THREAD_NAME"; then
  thread_refuse "omnilane: invalid --thread name '$THREAD_NAME' (want 1-64 characters: A-Z, a-z, 0-9, dot, underscore, hyphen; first character must be alphanumeric)"
fi
if [[ -n "$THREAD_NAME" && "$SESSION_REQUEST" == "live" ]]; then
  thread_refuse "omnilane: --thread cannot be combined with --live; threads run single-shot and a live session is already a conversation"
fi
if [[ -n "$THREAD_NAME" && -n "$OVERRIDE_VENDOR" ]]; then
  case "$OVERRIDE_VENDOR" in
    claude|codex|grok|gemini) ;;
    *)
      thread_refuse "omnilane: --thread is supported for claude, codex, grok and gemini only; resolved vendor '$OVERRIDE_VENDOR' cannot continue a thread"
      ;;
  esac
fi
if [[ "$SESSION_REQUEST" != "auto" && "$BACKGROUND" -ne 1 &&
      ! ( -n "$THREAD_NAME" && "$SESSION_REQUEST" == "single-shot" ) ]]; then
  echo "omnilane: --${SESSION_REQUEST} requires --background" >&2
  exit 2
fi

LANE="$1"
TASK="$2"
[[ "$NO_RESUME" == "0" || "$NO_RESUME" == "1" ]] || { echo 'omnilane: OMNILANE_NO_RESUME must be 0 or 1' >&2; exit 2; }
export OMNILANE_NO_RESUME="$NO_RESUME"
[[ "$LANE" =~ ^[a-z][a-z0-9-]*$ ]] || { echo "omnilane: invalid lane name" >&2; exit 2; }
# A typo like --mode advice must not fall through to the write-enabled branch.
[[ "$MODE" == "advise" || "$MODE" == "work" || "$MODE" == "sysops" ]] || { echo "omnilane: invalid --mode (advise|work|sysops)" >&2; exit 2; }
if [[ -n "$OVERRIDE_VENDOR" ]] &&
   ! [[ "$OVERRIDE_VENDOR" =~ ^(${OMNILANE_OVERRIDE_VENDOR_ALT})$ ]]; then
  echo "omnilane: invalid vendor (${OMNILANE_OVERRIDE_VENDOR_ALT})" >&2
  exit 2
fi

depth_guard
command -v python3 >/dev/null 2>&1 || {
  echo "omnilane: route and dispatch require Python 3.9 or newer; install python3, then run this again" >&2; exit 2
}
[[ "$AA_OPERATOR_ASSERTED_HUMAN" == "0" || "$AA_OPERATOR_ASSERTED_HUMAN" == "1" ]] || {
  echo "omnilane: OMNILANE_AA_OPERATOR_ASSERTED_HUMAN must be 0 or 1" >&2; exit 2
}
if [[ "$AA_OPERATOR_ASSERTED_HUMAN" == "1" && -n "$AA_CALLER_CONTEXT" ]]; then
  echo "omnilane: caller context and operator assertion are mutually exclusive" >&2
  exit 2
fi
[[ -n "$AA_POLICY_FILE" ]] || { echo "omnilane: AA policy path is empty" >&2; exit 2; }
if [[ -n "${OMNILANE_AA_TRANSPORT_OVERLAY:-}" ]]; then
  OMNILANE_AA_OVERLAY_SHA256="$(file_sha256 "$OMNILANE_AA_TRANSPORT_OVERLAY")"
  export OMNILANE_AA_OVERLAY_SHA256
  if [[ -z "${OMNILANE_AA_COMPATIBILITY_SHA256:-}" ]]; then
    OMNILANE_AA_COMPATIBILITY_SHA256="$(file_sha256 "$OMNILANE_REPO/config/transport-compatibility.json")"
    export OMNILANE_AA_COMPATIBILITY_SHA256
  fi
fi
# A model caller that passed no identity is read from the CLI that launched it:
# the harness sets those flags and the model cannot. An explicit file or the
# human assertion still wins; OMNILANE_AA_CALLER_FROM_PROCESS=0 keeps the
# file-only contract.
export OMNILANE_AA_CALLER_DIAGNOSTIC=""
if [[ "$AA_OPERATOR_ASSERTED_HUMAN" == "0" && -z "$AA_CALLER_CONTEXT" \
      && "${OMNILANE_AA_CALLER_FROM_PROCESS:-1}" != "0" ]]; then
  if [[ "${OMNILANE_REFUSAL_JSON_ONLY:-0}" == "1" ]]; then
    if derived_caller="$(python3 "$OMNILANE_REPO/scripts/lib/caller_identity.py" \
        --registry "$AA_POLICY_FILE")"; then
      AA_CALLER_CONTEXT="$derived_caller"
    fi
  elif derived_caller="$(OMNILANE_REFUSAL_JSON_ONLY=1 python3 "$OMNILANE_REPO/scripts/lib/caller_identity.py" \
      --registry "$AA_POLICY_FILE" 2>&1)"; then
    # whoami prints diagnostics first and its context path last.
    AA_CALLER_CONTEXT="${derived_caller##*$'\n'}"
    if [[ "$derived_caller" == *$'\n'* ]]; then
      printf '%s\n' "${derived_caller%$'\n'*}" >&2
    fi
  else
    OMNILANE_AA_CALLER_DIAGNOSTIC="$derived_caller"
  fi
fi
AA_POLICY_ACTIVE=1
if [[ -n "$OVERRIDE_VENDOR" || -n "$OVERRIDE_MODEL" || -n "$OVERRIDE_EFFORT" || -n "$AA_TARGET_CONFIG" ]]; then
  AA_EXPLICIT_TARGET=1
fi
case "$EXECUTOR" in
  cli) EXECUTOR_REASON="forced-cli" ;;
  auto|native)
    if [[ "$EXECUTOR" == "native" || -n "$NATIVE_CONTEXT" ]]; then
      # Resolve independently of installed executables. Native rejection may
      # fall back only to this exact CLI target, not to the next routing row.
      RESOLVE_WITH_CONTEXT=1
    fi ;;
  *) echo "omnilane: invalid executor (auto|native|cli)" >&2; exit 2 ;;
esac

CHAIN="$(raw_lane_line "$LANE")" || { echo "omnilane: unknown lane '$LANE' (try --list)" >&2; exit 2; }
if [[ "$INHERIT" -eq 1 ]]; then
  # A worker that inherits this caller's own model and effort runs inside the
  # harness: no lane target is resolved, no vendor CLI or transport overlay is
  # involved, and the lane is only a label for what the work is.
  [[ -z "$OVERRIDE_VENDOR$OVERRIDE_MODEL$OVERRIDE_EFFORT$AA_TARGET_CONFIG" ]] || {
    echo "omnilane: --inherit takes no --vendor, --model, --effort or --target-config; it overrides nothing" >&2
    exit 2
  }
  [[ "$EXECUTOR" != "cli" ]] || { echo "omnilane: --inherit is native only" >&2; exit 2; }
  command -v python3 >/dev/null 2>&1 || { echo "omnilane: native protocol requires Python 3" >&2; exit 2; }
  INHERIT_TIMEOUT="${OVERRIDE_TIMEOUT:-${OMNILANE_TIMEOUT:-600}}"
  [[ "$INHERIT_TIMEOUT" =~ ^[1-9][0-9]*$ ]] || {
    echo "omnilane: invalid timeout (want a positive integer of seconds)" >&2; exit 2
  }
  INHERIT_ARGS=(route --inherit --home "$OMNILANE_HOME" --executor native --lane "$LANE"
    --workdir "$WORKDIR" --mode "$MODE" --task="$TASK" --session "$SESSION_REQUEST"
    --thread "$THREAD_NAME" --policy "$AA_POLICY_FILE" --timeout "$INHERIT_TIMEOUT"
    --job-timeout "${OVERRIDE_JOB_TIMEOUT:-}" --idle-timeout "${OVERRIDE_IDLE_TIMEOUT:-}")
  [[ -z "$NATIVE_CONTEXT" ]] || INHERIT_ARGS+=(--context "$NATIVE_CONTEXT")
  if [[ "$AA_OPERATOR_ASSERTED_HUMAN" == "1" ]]; then
    INHERIT_ARGS+=(--operator-asserted-human)
  elif [[ -n "$AA_CALLER_CONTEXT" ]]; then
    INHERIT_ARGS+=(--caller-context "$AA_CALLER_CONTEXT")
  fi
  [[ "$BACKGROUND" -eq 0 ]] || INHERIT_ARGS+=(--background)
  [[ "$DRY_RUN" -eq 0 ]] || INHERIT_ARGS+=(--dry-run)
  if [[ "${OMNILANE_INHERIT_FALLBACK:-0}" == "1" ]]; then
    INHERIT_ARGS+=(--fallback-from-lane --fallback-refusal "${OMNILANE_INHERIT_FALLBACK_REFUSAL:-}"
      --fallback-host-file "${OMNILANE_INHERIT_FALLBACK_HOST_FILE:-}")
    [[ -n "$NATIVE_CONTEXT" || -z "${OMNILANE_INHERIT_FALLBACK_HOST_FILE:-}" ]] \
      || INHERIT_ARGS+=(--context-from-host)
  fi
  unset OMNILANE_INHERIT_FALLBACK OMNILANE_INHERIT_FALLBACK_REFUSAL OMNILANE_INHERIT_FALLBACK_HOST_FILE
  exec python3 "$OMNILANE_REPO/scripts/lib/native.py" "${INHERIT_ARGS[@]}"
fi
if [[ -n "$OVERRIDE_VENDOR" ]]; then
  if resolve_chain "$CHAIN" "$OVERRIDE_VENDOR"; then
    :
  else
    resolve_rc=$?
    case "$resolve_rc" in
      2) exit 2 ;;
      4)
        echo "omnilane: requested vendor '$OVERRIDE_VENDOR' is configured for lane '$LANE' but its CLI is unavailable" >&2
        exit 4
        ;;
    6)
      aa_print_refusal
      exit 3
      ;;
    5)
        echo "omnilane: requested vendor '$OVERRIDE_VENDOR' is not configured for lane '$LANE'" >&2
        exit 2
        ;;
      *)
        echo "omnilane: could not resolve requested vendor '$OVERRIDE_VENDOR' for lane '$LANE'" >&2
        exit 2
        ;;
    esac
  fi
else
  # A forced native executor keeps its own refusal for an off lane (exit 2).
  if [[ "${EXECUTOR:-}" != "native" ]] && chain_is_disabled "$CHAIN"; then
    # Not a refusal about the caller or the transport: the lane has no target at all.
    if [[ "${OMNILANE_REFUSAL_JSON_ONLY:-0}" == "1" ]]; then
      echo "omnilane: lane '$LANE' is disabled in routing config (chain:$CHAIN). Enable it in $OMNILANE_HOME/routing.local.yaml; 'omnilane list' shows the effective table." >&2
    else
      # Keep caller-controlled lane names in the JSON only.
      echo "omnilane: refused (lane-disabled): this lane is disabled in routing config. Next: omnilane list" >&2
    fi
    printf '{"allowed":false,"code":"lane-disabled","failed_gate":"lane-disabled","lane":"%s","next_command":"omnilane list"}\n' "$LANE" >&2
    exit 3
  fi
  resolve_rc=0
  resolve_chain "$CHAIN" || resolve_rc=$?
  if [[ "$resolve_rc" -eq 6 ]]; then
    aa_print_refusal
    inherit_fallback
    exit 3
  elif [[ "$resolve_rc" -ne 0 ]]; then
    headline="omnilane: no eligible available target for lane '$LANE' (chain:$CHAIN)."
    [[ -z "$AA_LAST_DECISION" ]] || explain_missing_clis "$CHAIN"
    if [[ -z "$AA_LAST_DECISION" || "${OMNILANE_REFUSAL_JSON_ONLY:-0}" == "1" ]]; then
      echo "$headline" >&2
    fi
    if [[ -n "$AA_LAST_DECISION" ]]; then
      aa_print_refusal "$headline"
      inherit_fallback
    fi
    exit 4
  fi
fi

quota_preflight || exit $?
FIELDS=("${RESOLVED_FIELDS[@]}")
VENDOR="${FIELDS[0]}"; MODEL="${FIELDS[1]:-}"; EFFORT="${FIELDS[2]:-}"
[[ -n "$OVERRIDE_MODEL" ]] && MODEL="$OVERRIDE_MODEL"
[[ -n "$OVERRIDE_EFFORT" ]] && EFFORT="$OVERRIDE_EFFORT"

AA_REGISTRY_SHA256="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["registry_sha256"])' "$AA_SELECTED_DECISION")"
AA_CALLER_SHA256="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1]).get("caller_context_sha256", ""))' "$AA_SELECTED_DECISION")"
export OMNILANE_AA_POLICY_FILE="$AA_POLICY_FILE"
export OMNILANE_AA_REGISTRY_SHA256="$AA_REGISTRY_SHA256"
export OMNILANE_AA_CALLER_CONTEXT="$AA_CALLER_CONTEXT"
export OMNILANE_AA_CALLER_SHA256="$AA_CALLER_SHA256"
export OMNILANE_AA_OPERATOR_ASSERTED_HUMAN="$AA_OPERATOR_ASSERTED_HUMAN"
export OMNILANE_AA_VOTE_PREFLIGHT="$AA_VOTE_PREFLIGHT"

# Shared routing fields are fixed before executor selection. Native never
# sources runners or launches a shell agent.
TIMEOUT="$OVERRIDE_TIMEOUT"
if [[ -z "$TIMEOUT" ]]; then
  LANE_TIMEOUT_VAR="OMNILANE_TIMEOUT_$(printf '%s' "${LANE//-/_}" | tr '[:lower:]' '[:upper:]')"
  TIMEOUT="${!LANE_TIMEOUT_VAR:-}"
fi
[[ -n "$TIMEOUT" ]] || TIMEOUT="${OMNILANE_TIMEOUT:-600}"
[[ "$TIMEOUT" =~ ^[1-9][0-9]*$ ]] || {
  echo "omnilane: invalid timeout (want a positive integer of seconds)" >&2; exit 2
}
if [[ "$RESOLVE_WITH_CONTEXT" -eq 1 ]]; then
  command -v python3 >/dev/null 2>&1 || { echo "omnilane: native protocol requires Python 3" >&2; exit 2; }
  NATIVE_JOB_VAR="OMNILANE_JOB_TIMEOUT_$(printf '%s' "${LANE//-/_}" | tr '[:lower:]' '[:upper:]')"
  NATIVE_ARGS=(route --home "$OMNILANE_HOME" --executor "$EXECUTOR" --lane "$LANE"
    --vendor "$VENDOR" --model="$MODEL" --effort="$EFFORT" --workdir "$WORKDIR"
    --mode "$MODE" --task="$TASK" --session "$SESSION_REQUEST" --thread "$THREAD_NAME"
    --policy "$AA_POLICY_FILE" --expected-registry-sha256 "$AA_REGISTRY_SHA256"
    --timeout "$TIMEOUT" --job-timeout "${OVERRIDE_JOB_TIMEOUT:-${!NATIVE_JOB_VAR:-${OMNILANE_JOB_TIMEOUT:-}}}"
    --idle-timeout "${OVERRIDE_IDLE_TIMEOUT:-${OMNILANE_IDLE_TIMEOUT:-}}")
  [[ -z "$NATIVE_CONTEXT" ]] || NATIVE_ARGS+=(--context "$NATIVE_CONTEXT")
  [[ -z "$AA_TARGET_CONFIG" ]] || NATIVE_ARGS+=(--target-config "$AA_TARGET_CONFIG")
  if [[ "$AA_OPERATOR_ASSERTED_HUMAN" == "1" ]]; then
    NATIVE_ARGS+=(--operator-asserted-human)
  elif [[ -n "$AA_CALLER_CONTEXT" ]]; then
    NATIVE_ARGS+=(--caller-context "$AA_CALLER_CONTEXT")
    [[ -z "$AA_CALLER_SHA256" ]] || NATIVE_ARGS+=(--expected-caller-sha256 "$AA_CALLER_SHA256")
  fi
  [[ "$BACKGROUND" -eq 0 ]] || NATIVE_ARGS+=(--background)
  [[ "$DRY_RUN" -eq 0 ]] || NATIVE_ARGS+=(--dry-run)
  [[ -z "$QUOTA_DECISION" ]] || NATIVE_ARGS+=(--quota-decision "$QUOTA_DECISION")
  NATIVE_RC=0
  NATIVE_OUTPUT="$(python3 "$OMNILANE_REPO/scripts/lib/native.py" "${NATIVE_ARGS[@]}")" || NATIVE_RC=$?
  if [[ "$NATIVE_RC" -eq 0 ]]; then
    quota_emit_notice
    printf '%s\n' "$NATIVE_OUTPUT"
    exit 0
  elif [[ "$NATIVE_RC" -ne 10 ]]; then
    exit "$NATIVE_RC"
  fi
  EXECUTOR_REASON="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["reason"])' "$NATIVE_OUTPUT")"
  MODEL="$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["model"])' "$NATIVE_OUTPUT")"
  [[ "$VENDOR" == "off" ]] || routing_candidate_available "$VENDOR" "$MODEL" || {
    echo "omnilane: native rejected ($EXECUTOR_REASON); exact CLI target '$VENDOR' unavailable; no vendor/model substitution" >&2
    exit 4
  }
fi

if [[ -n "$THREAD_NAME" ]]; then
  case "$VENDOR" in
    claude|codex|grok|gemini) ;;
    *)
      thread_refuse "omnilane: --thread is supported for claude, codex, grok and gemini only; resolved vendor '$VENDOR' cannot continue a thread"
      ;;
  esac
  THREAD_WORKDIR="$(cd -- "$WORKDIR" 2>/dev/null && pwd -P)" || {
    thread_refuse "omnilane: thread $THREAD_NAME workdir is not accessible: $WORKDIR"
  }
  WORKDIR="$THREAD_WORKDIR"
  THREADS_ROOT="$OMNILANE_HOME/threads"
  if [[ -L "$THREADS_ROOT" || ( -e "$THREADS_ROOT" && ! -d "$THREADS_ROOT" ) ]]; then
    thread_refuse "omnilane: unsafe thread store path (want real directory): $THREADS_ROOT"
  fi
  THREAD_STATE_FILE="$THREADS_ROOT/$THREAD_NAME.json"
  if [[ -e "$THREAD_STATE_FILE" || -L "$THREAD_STATE_FILE" ]]; then
    read_thread_state "$THREAD_STATE_FILE" "$THREAD_NAME" || {
      thread_refuse "omnilane: thread $THREAD_NAME state is not safely readable"
    }
    if [[ "$THREAD_STATE_VENDOR" != "$VENDOR" ]]; then
      thread_refuse "omnilane: thread $THREAD_NAME pinned vendor '$THREAD_STATE_VENDOR' but resolved vendor is '$VENDOR'"
    fi
    if [[ "$THREAD_STATE_MODEL" != "$MODEL" ]]; then
      thread_refuse "omnilane: thread $THREAD_NAME pinned model '$THREAD_STATE_MODEL' but resolved model is '$MODEL'"
    fi
    if [[ "$THREAD_STATE_EFFORT" != "$EFFORT" ]]; then
      thread_refuse "omnilane: thread $THREAD_NAME pinned effort '$THREAD_STATE_EFFORT' but resolved effort is '$EFFORT'"
    fi
    if [[ "$THREAD_STATE_WORKDIR" != "$WORKDIR" ]]; then
      thread_refuse "omnilane: thread $THREAD_NAME pinned workdir '$THREAD_STATE_WORKDIR' but effective workdir is '$WORKDIR'"
    fi
    THREAD_MODE="resume"
    THREAD_ID="$THREAD_STATE_SESSION_ID"
    THREAD_TURN=$((THREAD_STATE_TURNS + 1))
    THREAD_CREATED="$THREAD_STATE_CREATED"
  else
    THREAD_MODE="new"
    case "$VENDOR" in
      codex|gemini) THREAD_ID="pending" ;;
      *)
        THREAD_ID="$(generate_thread_id)" || {
          thread_refuse "omnilane: thread $THREAD_NAME could not generate a session id"
        }
        ;;
    esac
    THREAD_TURN=1
    THREAD_CREATED=""
  fi
  export OMNILANE_THREAD_MODE="$THREAD_MODE"
  export OMNILANE_THREAD_ID="$THREAD_ID"
  export OMNILANE_THREAD_NAME="$THREAD_NAME"
fi

if [[ "$VENDOR" == "off" ]]; then
  echo "omnilane: lane '$LANE' is disabled in routing config" >&2; exit 3
fi
RUNNER="$OMNILANE_REPO/scripts/runners/run-$VENDOR.sh"
[[ -x "$RUNNER" ]] || { echo "omnilane: no runner for vendor '$VENDOR'" >&2; exit 2; }

# Fail closed before creating job state or starting a provider when the selected
# runtime cannot enforce the requested mode. Dry-run reports the same gap.
if [[ "$VENDOR" == "grok" && "$MODE" == "work" && "$(uname -s)" == "Darwin" ]]; then
  if [[ "$OMNILANE_GROK_MACOS_WORK_UNCONFINED" == "1" ]]; then
    [[ "$SESSION_REQUEST" != "live" ]] || {
      echo 'omnilane: Grok macOS unconfined opt-in covers single-shot work only; --live ACP work is unsupported' >&2
      exit 2
    }
    GROK_WORK_UNCONFINED=1
    grok_work_notice >&2
  else
  echo "omnilane: Grok work requires disabled agent-tool network; xAI CLI child-network restrictions are not enforced on macOS" >&2
  exit 2
  fi
fi

SESSION_MODE="single-shot"
if [[ -z "$THREAD_NAME" && "$SESSION_REQUEST" != "single-shot" && "$BACKGROUND" -eq 1 ]] &&
   live_vendor_capable "$VENDOR" &&
   [[ "$SESSION_REQUEST" == "live" || "$VENDOR" == "claude" || "$VENDOR" == "gemini" ]]; then
  # Preserve established auto behavior: Codex/Grok require an explicit --live.
  # Claude/Gemini retain their existing auto-selected resident sessions, but
  # only in the background: a foreground caller cannot send follow-ups, and a
  # resident session there only closes on the idle cap or the call timeout,
  # turning a finished answer into exit 124.
    # Grok ACP currently exposes no enforceable restricted policy.
    # Only explicit sysops dispatch may use its resident ACP session.
    if [[ "$VENDOR" != "grok" || "$MODE" == "sysops" ]]; then
      SESSION_MODE="live"
    fi
fi
if [[ "$SESSION_REQUEST" == "live" ]]; then
    if [[ "$VENDOR" == "grok" && "$MODE" != "sysops" ]]; then
      echo "omnilane: Grok --live supports only explicit --mode sysops; restricted ACP policy is unavailable" >&2
    exit 2
  elif ! live_vendor_capable "$VENDOR"; then
    echo "omnilane: vendor '$VENDOR' cannot run live; live-capable vendors: $(live_capable_vendors)" >&2
    exit 2
  fi
fi
export OMNILANE_SESSION_MODE="$SESSION_MODE"
if [[ "$SESSION_REQUEST" == "live" ]]; then
  export OMNILANE_LIVE_REQUIRED=1
else
  export OMNILANE_LIVE_REQUIRED=0
fi

# Watchdog seconds: --timeout > per-lane OMNILANE_TIMEOUT_<LANE> > OMNILANE_TIMEOUT > 600.
# Resolve here and export so every runner (and vote's sub-runners) inherits the
# same value without a per-runner code change; they already read OMNILANE_TIMEOUT.
# This bounds each runner CLI call, not the whole dispatch (see header note).
export OMNILANE_TIMEOUT="$TIMEOUT"

IDLE_TIMEOUT="$OVERRIDE_IDLE_TIMEOUT"
[[ -n "$IDLE_TIMEOUT" ]] || IDLE_TIMEOUT="${OMNILANE_IDLE_TIMEOUT:-900}"
[[ "$IDLE_TIMEOUT" =~ ^(0|[1-9][0-9]*)$ ]] || {
  echo "omnilane: invalid idle timeout (want a non-negative integer of seconds)" >&2
  exit 2
}
export OMNILANE_IDLE_TIMEOUT="$IDLE_TIMEOUT"
# The idle cap only exists inside a live mailbox, so a single-shot dispatch
# would be told about a limit that never applies to it.
emit_dispatch_limit_notices() {
if [[ "$SESSION_MODE" == "live" && "$IDLE_TIMEOUT" -gt 0 && "$TIMEOUT" -gt "$IDLE_TIMEOUT" ]]; then
  echo "omnilane: --timeout is ${TIMEOUT}s, but the independent live mailbox idle cap remains ${IDLE_TIMEOUT}s; adjust it with --idle-timeout SECONDS" >&2
elif [[ "$SESSION_MODE" == "live" && "$SESSION_REQUEST" != "live" && "$IDLE_TIMEOUT" -gt 0 ]]; then
  echo "omnilane: --timeout ${TIMEOUT}s, idle cap ${IDLE_TIMEOUT}s: the idle cap cannot close the session before the per-call timeout; the foreman should jobs close ID after reading the answer or use --single-shot" >&2
elif [[ "$SESSION_MODE" == "live" && "$SESSION_REQUEST" != "live" ]]; then
  echo "omnilane: --idle-timeout 0 disables the idle cap; only the per-call timeout or jobs close ends it; the foreman should jobs close ID after reading the answer or use --single-shot" >&2
fi
}


JOB_SUPERVISOR="$OMNILANE_REPO/scripts/lib/job-timeout.pl"
JOB_WORKER_SOURCE="$OMNILANE_REPO/scripts/lib/job-worker.sh"
# Pinned deliberately: /bin/bash is 3.2 on macOS while a PATH bash is typically
# 5.x, so the worker and every library it sources must stay bash-3.2 compatible.
# No declare -A, mapfile, ${v,,}, [[ -v ]], ;;&, EPOCHSECONDS or coproc.
JOB_WORKER_BASH="/bin/bash"
[[ -x "$JOB_WORKER_BASH" ]] || { echo "omnilane: fixed worker interpreter is unavailable: $JOB_WORKER_BASH" >&2; exit 2; }
JOB_WORKER_BASH_VERSION="$($JOB_WORKER_BASH -c 'printf %s "$BASH_VERSION"')"

# Optional whole-job seconds: flag > per-lane env > global env > automatic
# non-Git Codex work guard > disabled.
# Validate lexically only. Bash arithmetic recursively evaluates variable text,
# so untrusted timeout text must never enter [[ -gt ]] or $((...)).
JOB_TIMEOUT="$OVERRIDE_JOB_TIMEOUT"
if [[ -z "$JOB_TIMEOUT" ]]; then
  LANE_JOB_TIMEOUT_VAR="OMNILANE_JOB_TIMEOUT_$(printf '%s' "${LANE//-/_}" | tr '[:lower:]' '[:upper:]')"
  JOB_TIMEOUT="${!LANE_JOB_TIMEOUT_VAR:-}"
fi
[[ -n "$JOB_TIMEOUT" ]] || JOB_TIMEOUT="${OMNILANE_JOB_TIMEOUT:-}"
CODEX_NONGIT_WORK=0
CODEX_NONGIT_AUTO_JOB_TIMEOUT=0
if [[ "$VENDOR" == "codex" && ( "$MODE" == "work" || "$MODE" == "sysops" ) ]]; then
  # The target directory is authoritative. Caller-supplied GIT_* state must not
  # redirect or corrupt discovery, so probe with a minimal clean environment.
  GIT_WORKTREE_STATE="$(env -i PATH="$PATH" HOME="${HOME:-}" \
    git -C "$WORKDIR" rev-parse --is-inside-work-tree 2>/dev/null || true)"
  if [[ "$GIT_WORKTREE_STATE" != "true" ]]; then
    CODEX_NONGIT_WORK=1
    if [[ -z "$JOB_TIMEOUT" ]]; then
      if [[ -f "$JOB_SUPERVISOR" ]] && command -v perl &>/dev/null &&
         perl -MPOSIX=setsid -MTime::HiRes=clock_gettime,CLOCK_MONOTONIC -e 'exit 0' \
           >/dev/null 2>&1; then
        CODEX_NONGIT_AUTO_JOB_TIMEOUT=1
        # Preserve the per-call budget while adding process-group cleanup. The
        # supervisor accepts at most nine digits, so larger values receive its
        # effective ceiling rather than making non-Git work unavailable.
        if [[ "$TIMEOUT" =~ ^[1-9][0-9]{0,8}$ ]]; then
          JOB_TIMEOUT="$TIMEOUT"
        else
          JOB_TIMEOUT=999999999
        fi
      else
        echo "omnilane: automatic non-Git Codex job guard is unavailable; continuing without a whole-job fuse (the per-call watchdog path remains)" >&2
      fi
    fi
  fi
fi
if [[ -n "$JOB_TIMEOUT" && ! "$JOB_TIMEOUT" =~ ^[1-9][0-9]{0,8}$ ]]; then
  echo "omnilane: invalid job timeout (want 1..999999999 seconds)" >&2
  exit 2
fi
JOB_TIMEOUT_JSON="${JOB_TIMEOUT:-null}"
unset OMNILANE_JOB_SUPERVISED
[[ -x "$JOB_WORKER_SOURCE" ]] || { echo "omnilane: internal job worker is unavailable" >&2; exit 2; }
if [[ -n "$JOB_TIMEOUT" || "$BACKGROUND" == "1" ]]; then
  [[ -f "$JOB_SUPERVISOR" ]] || { echo "omnilane: job supervisor is unavailable" >&2; exit 2; }
  command -v perl &>/dev/null || { echo "omnilane: background jobs and --job-timeout require perl" >&2; exit 2; }
  perl -MPOSIX=setsid -MTime::HiRes=clock_gettime,CLOCK_MONOTONIC -e 'exit 0' \
    >/dev/null 2>&1 || { echo "omnilane: perl lacks whole-job timeout support (Time::HiRes); install the full perl package, then run this again" >&2; exit 2; }
fi

JOBS_ROOT="$OMNILANE_HOME/jobs"
if [[ -L "$JOBS_ROOT" || ( -e "$JOBS_ROOT" && ! -d "$JOBS_ROOT" ) ]]; then
  echo "omnilane: unsafe jobs store path (want a real directory): $JOBS_ROOT" >&2
  exit 1
fi

# Capture once, including all trailing newlines; the receipt is never the task.
TASK_STAGE="$(umask 077; mktemp "${TMPDIR:-/tmp}/omnilane-task.XXXXXX")" || exit 2
TASK_PLAN=""
cleanup_task_stage() {
  [[ ! -s "$TASK_PLAN" ]] || python3 "$OMNILANE_REPO/scripts/lib/prompt_transport.py" cleanup "$TASK_PLAN" || true
  rm -f "$TASK_STAGE"
  [[ -z "$TASK_PLAN" ]] || rm -f "$TASK_PLAN"
}
trap cleanup_task_stage EXIT
TASK_PLAN="$(umask 077; mktemp "${TMPDIR:-/tmp}/omnilane-plan.XXXXXX")" || exit 2
TASK_SOURCE=argument
if [[ "$TASK" == "-" ]]; then
  TASK_SOURCE=stdin
  cat > "$TASK_STAGE"
else
  printf '%s\n' "$TASK" > "$TASK_STAGE"
fi
TASK_PREFIX_BYTES=0
if prompt_counts_worker_rules "$VENDOR" "$SESSION_MODE"; then TASK_PREFIX_BYTES="$(worker_rules_bytes)"; fi
PROMPT_PLAN_ARGS=(plan "$TASK_STAGE" --vendor "$VENDOR" --mode "$MODE" --session "$SESSION_MODE"
  --workdir "$WORKDIR" --prefix "$TASK_PREFIX_BYTES")
python3 "$OMNILANE_REPO/scripts/lib/prompt_transport.py" "${PROMPT_PLAN_ARGS[@]}" > "$TASK_PLAN" || exit 2

if [[ "$DRY_RUN" -eq 1 ]]; then
  # Internal goal transaction: stage before its lock/intent, then transfer the
  # receipt to the real dispatch. Ordinary --dry-run never stages anything.
  if [[ -n "${OMNILANE_GOAL_PREPARE_FILE:-}" ]]; then
    python3 "$OMNILANE_REPO/scripts/lib/prompt_transport.py" "${PROMPT_PLAN_ARGS[@]}" --stage > "$TASK_PLAN" || exit 2
    [[ -f "$OMNILANE_GOAL_PREPARE_FILE" && ! -L "$OMNILANE_GOAL_PREPARE_FILE" ]] || exit 2
    cat "$TASK_PLAN" > "$OMNILANE_GOAL_PREPARE_FILE" || exit 2
    rm -f "$TASK_STAGE" "$TASK_PLAN"
    trap - EXIT
    exit 0
  fi
  quota_emit_notice
  emit_dispatch_limit_notices
  print_dry_run_plan
  python3 - "$TASK_PLAN" <<'BRIEF_PLAN'
import json,sys
p=json.load(open(sys.argv[1]))
# Absent lines mean inline delivery, so ordinary previews keep their bytes.
if p["delivery"]!="inline": print("task_tier=%s\ntask_delivery=%s\ntask_bytes=%s\ntask_sha256=%s" % (p["tier"],p["delivery"],p["bytes"],p["sha256"]))
BRIEF_PLAN
  exit 0
fi

# Without a recorded start time a job can never be signalled safely. A background
# dispatch reports its ID before the worker writes one, so refuse here while the
# caller can still see the reason and no job directory exists.
command -v ps >/dev/null 2>&1 || {
  echo "omnilane: the 'ps' command is not installed, so no job was started. Install it (Debian/Ubuntu: apt-get install procps; Fedora: dnf install procps-ng), then run this again." >&2
  exit 1
}
can_record_start_time || {
  [[ $? -ne "$PS_TIMED_OUT" ]] || { echo "omnilane: ps did not answer within ${PS_START_LIMIT}s, so no job was started." >&2; exit 1; }
  echo "omnilane: ps cannot read process start times here, so no job was started. A sandbox usually causes this; rerun outside the sandbox (from a normal terminal, or by approving the unsandboxed run)." >&2
  exit 1
}
# Stage before thread/job/goal state, but only after the process-identity gate.
if [[ -n "${OMNILANE_PREPARED_BRIEF:-}" ]]; then
  PROMPT_PLAN_ARGS+=(--prepared "$OMNILANE_PREPARED_BRIEF")
fi
python3 "$OMNILANE_REPO/scripts/lib/prompt_transport.py" "${PROMPT_PLAN_ARGS[@]}" --stage > "$TASK_PLAN" || exit 2
unset OMNILANE_PREPARED_BRIEF OMNILANE_GOAL_PREPARE_FILE
quota_emit_notice
emit_dispatch_limit_notices
printf 'omnilane: executor=cli reason=%s\n' "$EXECUTOR_REASON" >&2
if [[ "$EXECUTOR_REASON" == "no-native-context" && -n "$AA_CALLER_CONTEXT" && -r "$AA_CALLER_CONTEXT" ]]; then
  CALLER_VENDOR="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["caller"]["vendor"])' "$AA_CALLER_CONTEXT" 2>/dev/null || true)"
  if [[ -n "$CALLER_VENDOR" && "$CALLER_VENDOR" == "$VENDOR" ]]; then
    # Same vendor is not same model, so this is an offer, never a silent switch.
    echo "omnilane: the target is this harness's own vendor, yet it goes out through an external CLI because no capability file was given. To use your own sub-agent tool: omnilane native-context --workdir \"$WORKDIR\", then pass --native-context FILE (or --inherit for a worker on your own model and effort)" >&2
  fi
fi
if [[ -n "$THREAD_NAME" ]]; then
  prepare_threads_store || thread_refuse "omnilane: thread store could not be prepared"
fi
mkdir -p "$OMNILANE_HOME"
if [[ ! -d "$JOBS_ROOT" ]]; then
  mkdir -m 700 "$JOBS_ROOT"
fi
[[ -d "$JOBS_ROOT" && ! -L "$JOBS_ROOT" ]] || {
  echo "omnilane: jobs store changed while preparing it" >&2
  exit 1
}
# Prompts and model answers may contain private source code or credentials.
# Keep the privacy boundary on Omnilane's own job store instead of changing the
# runner umask, which would also affect files a model creates in --mode work.
chmod 700 "$JOBS_ROOT"
JOB_ID="$(date +%Y%m%d-%H%M%S)-$$-$RANDOM"
JOB_DIR="$JOBS_ROOT/$JOB_ID"
# An exclusive directory allocation prevents a generated-ID collision from
# claiming somebody else's existing PID/exit evidence.
mkdir -m 700 "$JOB_DIR"
if [[ -n "$GOAL_INTENT_REF" ]]; then
  [[ "$BACKGROUND" == "1" ]] || { rmdir "$JOB_DIR"; echo "omnilane: goal intent requires background dispatch" >&2; exit 2; }
  # The worker gets the exact stdin bytes, but the fingerprint keeps the
  # pre-1 MiB rule ($(cat) semantics) so existing failures.json still match.
  # goal-loop.sh computes the same value with the same expression.
  if [[ "$TASK_SOURCE" == "stdin" ]]; then
    GOAL_TASK_FINGERPRINT="$(python3 -c 'import hashlib,sys; d=sys.stdin.buffer.read(); d=d.replace(b"\0",b"").rstrip(b"\n") if sys.argv[2]=="stdin" else d; print(hashlib.sha256(sys.argv[1].encode("utf-8")+b"\0"+d).hexdigest())' "$LANE" stdin < "$TASK_STAGE")"
  else
    GOAL_TASK_FINGERPRINT="$(printf '%s' "$TASK" | python3 -c 'import hashlib,sys; d=sys.stdin.buffer.read(); d=d.replace(b"\0",b"").rstrip(b"\n") if sys.argv[2]=="stdin" else d; print(hashlib.sha256(sys.argv[1].encode("utf-8")+b"\0"+d).hexdigest())' "$LANE" argument)"
  fi
  if ! python3 "$OMNILANE_REPO/scripts/lib/goal_dispatch.py" claim \
    "$OMNILANE_HOME" "$GOAL_INTENT_REF" "$JOB_ID" "$LANE" "$GOAL_TASK_FINGERPRINT"; then
    # Remove only our new, still-empty scaffold. Never fabricate an exit:
    # publication may have claimed this ID before a directory-fsync failure.
    rmdir "$JOB_DIR" 2>/dev/null || true
    exit 1
  fi
fi
# Snapshot authorizer separately from the worker identity. Never hand a worker
# its parent's identity as its own caller context.
python3 - "$OMNILANE_REPO" "$JOB_DIR" "$AA_POLICY_FILE" "$AA_REGISTRY_SHA256" "$AA_CALLER_CONTEXT" "$AA_CALLER_SHA256" "$AA_SELECTED_DECISION" "$VENDOR" <<'AA_PUBLISH'
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]) / "scripts/lib"))
import aa_policy
_, repo, directory, policy, policy_sha, context, context_sha, raw, vendor = sys.argv
registry, _ = aa_policy.load_registry(policy, policy_sha)
caller = aa_policy.load_caller(context, registry, context_sha)[0] if context else None
decision = json.loads(raw)
if vendor == "vote":
    decision["target_config_id"] = None
    decision["child_context"] = None
    decision["target_request"] = {"vendor": "vote", "model": None, "effort": None}
aa_policy.publish_context(directory, registry, caller, decision, policy)
AA_PUBLISH
AA_POLICY_FILE="$JOB_DIR/aa-registry.json"
AA_REGISTRY_SHA256="$(file_sha256 "$AA_POLICY_FILE")"
AA_CALLER_CONTEXT=""
AA_CALLER_SHA256=""
if [[ -f "$JOB_DIR/aa-authorizer.json" ]]; then
  AA_CALLER_CONTEXT="$JOB_DIR/aa-authorizer.json"
  AA_CALLER_SHA256="$(file_sha256 "$AA_CALLER_CONTEXT")"
fi
export OMNILANE_AA_POLICY_FILE="$AA_POLICY_FILE"
export OMNILANE_AA_REGISTRY_SHA256="$AA_REGISTRY_SHA256"
export OMNILANE_AA_AUTHORIZER_CONTEXT="$AA_CALLER_CONTEXT"
export OMNILANE_AA_AUTHORIZER_SHA256="$AA_CALLER_SHA256"
export OMNILANE_AA_AUTHORIZER_HUMAN="$AA_OPERATOR_ASSERTED_HUMAN"
export OMNILANE_AA_CONTEXT_DIR="$JOB_DIR"
export OMNILANE_AA_TARGET_CONFIG="$AA_TARGET_CONFIG"
# Human exemptions belong only to this operator launch, never to a model child.
unset OMNILANE_AA_OPERATOR_ASSERTED_HUMAN
export OMNILANE_AA_CALLER_CONTEXT=""
export OMNILANE_AA_CALLER_SHA256=""
if [[ -f "$JOB_DIR/aa-child-context.json" ]]; then
  export OMNILANE_AA_CALLER_CONTEXT="$JOB_DIR/aa-child-context.json"
  OMNILANE_AA_CALLER_SHA256="$(file_sha256 "$JOB_DIR/aa-child-context.json")"
  export OMNILANE_AA_CALLER_SHA256
fi
JOB_WORKER="$JOB_DIR/job-worker.sh"
JOB_WORKER_TMP="$JOB_DIR/.job-worker.tmp.$$-$RANDOM"
(umask 077; cat "$JOB_WORKER_SOURCE" > "$JOB_WORKER_TMP")
chmod 400 "$JOB_WORKER_TMP"
mv "$JOB_WORKER_TMP" "$JOB_WORKER"
JOB_WORKER_SOURCE_SHA256="$(file_sha256 "$JOB_WORKER_SOURCE")" || exit 2
JOB_WORKER_SHA256="$(file_sha256 "$JOB_WORKER")" || exit 2
if [[ "$JOB_WORKER_SHA256" != "$JOB_WORKER_SOURCE_SHA256" ]]; then
  echo "omnilane: job worker source changed while creating the per-job snapshot" >&2
  exit 1
fi
FOREMAN_SESSION=""
if [[ -n "${CLAUDE_CODE_SESSION_ID+x}" ]]; then
  if [[ "$CLAUDE_CODE_SESSION_ID" =~ ^[A-Za-z0-9._:-]+$ &&
    "${#CLAUDE_CODE_SESSION_ID}" -le 256 ]]; then
    FOREMAN_SESSION="$CLAUDE_CODE_SESSION_ID"
  fi
elif resolved_foreman_session="$(find_foreman_session "$$" 2>/dev/null)"; then
  FOREMAN_SESSION="$resolved_foreman_session"
fi

(umask 077; cat "$TASK_STAGE" > "$JOB_DIR/task.txt"; cat "$TASK_PLAN" > "$JOB_DIR/brief.json") || exit 1
python3 - "$JOB_DIR" <<'BRIEF_DELIVER'
import json,sys
from pathlib import Path
j=Path(sys.argv[1]); p=json.loads((j/'brief.json').read_text())
if p['delivery']=='file':
    f=j/'transport-task.txt'; f.write_bytes(p['pointer'].encode()); f.chmod(0o600)
BRIEF_DELIVER
rm -f "$TASK_STAGE" "$TASK_PLAN"
trap - EXIT
# job-worker drops the one newline task.txt adds after an argument task.
export OMNILANE_TASK_SOURCE="$TASK_SOURCE"

# meta "timeout" is the resolved per-CLI-call watchdog cap, not a whole-job total.

THREAD_TURN_JSON="${THREAD_TURN:-null}"
META_TMP="$JOB_DIR/.meta.tmp.$$-$RANDOM"
if [[ -n "$THREAD_NAME" ]]; then
  (umask 077; printf '{"lane":"%s","vendor":"%s","session_mode":"%s","idle_timeout":%s,"model":"%s","effort":"%s","timeout":%s,"job_timeout":%s,"mode":"%s","workdir":"%s","foreman_session":"%s","thread":"%s","thread_turn":%s,"candidate":"%s/%s","started":"%s"}\n' \
    "$(json_escape "$LANE")" "$(json_escape "$VENDOR")" "$(json_escape "$SESSION_MODE")" \
    "$IDLE_TIMEOUT" "$(json_escape "$MODEL")" "$(json_escape "$EFFORT")" \
    "$TIMEOUT" "$JOB_TIMEOUT_JSON" "$(json_escape "$MODE")" \
    "$(json_escape "$WORKDIR")" "$(json_escape "$FOREMAN_SESSION")" \
    "$(json_escape "$THREAD_NAME")" "$THREAD_TURN_JSON" \
    "$RESOLVED_IDX" "$RESOLVED_TOTAL" \
    "$(date -u +%FT%TZ)" > "$META_TMP")
else
  (umask 077; printf '{"lane":"%s","vendor":"%s","session_mode":"%s","idle_timeout":%s,"model":"%s","effort":"%s","timeout":%s,"job_timeout":%s,"mode":"%s","workdir":"%s","foreman_session":"%s","candidate":"%s/%s","started":"%s"}\n' \
    "$(json_escape "$LANE")" "$(json_escape "$VENDOR")" "$(json_escape "$SESSION_MODE")" \
    "$IDLE_TIMEOUT" "$(json_escape "$MODEL")" "$(json_escape "$EFFORT")" \
    "$TIMEOUT" "$JOB_TIMEOUT_JSON" "$(json_escape "$MODE")" \
    "$(json_escape "$WORKDIR")" "$(json_escape "$FOREMAN_SESSION")" \
    "$RESOLVED_IDX" "$RESOLVED_TOTAL" \
    "$(date -u +%FT%TZ)" > "$META_TMP")
fi

META_BASE="$(cat "$META_TMP")"
if [[ "$META_BASE" != *'}' ]]; then
  rm "$META_TMP" 2>/dev/null || true
  echo "omnilane: cannot add worker provenance to malformed meta.json" >&2
  exit 1
fi
META_BASE="${META_BASE%\}}"
META_BASE="$META_BASE,\"executor\":\"cli\",\"executor_reason\":\"$(json_escape "$EXECUTOR_REASON")\""
if [[ -n "$QUOTA_DECISION" ]]; then
  QUOTA_JOB_DECISION="$(python3 -c 'import json,sys; value=json.loads(sys.argv[1]); value["job_id"]=sys.argv[2]; print(json.dumps(value,separators=(",",":")))' "$QUOTA_DECISION" "$JOB_ID")"
fi
[[ "$GROK_WORK_UNCONFINED" -eq 0 ]] || META_BASE="$META_BASE,\"isolation\":\"none\""
printf '%s,"worker_interpreter_path":"%s","worker_interpreter_version":"%s","job_worker_source_path":"%s","job_worker_source_sha256":"%s","job_worker_path":"%s","job_worker_sha256":"%s"}\n' \
  "$META_BASE" "$(json_escape "$JOB_WORKER_BASH")" \
  "$(json_escape "$JOB_WORKER_BASH_VERSION")" "$(json_escape "$JOB_WORKER_SOURCE")" \
  "$(json_escape "$JOB_WORKER_SOURCE_SHA256")" "$(json_escape "$JOB_WORKER")" \
  "$(json_escape "$JOB_WORKER_SHA256")" \
  > "$META_TMP"
json_file_round_trip_valid "$META_TMP" || exit 1
chmod 600 "$META_TMP"
if [[ -n "$QUOTA_DECISION" ]]; then
  python3 "$OMNILANE_REPO/scripts/lib/quota_preflight.py" persist \
    --path="$JOB_DIR/quota-preflight.json" --decision="$QUOTA_JOB_DECISION"
fi
mv "$META_TMP" "$JOB_DIR/meta.json"
# jobs cancel signals a process group only for jobs marked here. It is written
# before the PID, and only where run_job starts the job supervisor.
if [[ -n "$JOB_TIMEOUT" || "$BACKGROUND" == "1" ]]; then
  (umask 077; printf '1\n' > "$JOB_DIR/supervised")
fi

if [[ -n "$THREAD_NAME" ]]; then
  # The goal caller requires exactly the claimed job ID on stdout. Its private
  # intent was validated above; ordinary dispatch keeps its existing notice.
  if [[ -n "$GOAL_INTENT_REF" ]]; then
    printf 'omnilane: thread %s turn %s (%s session %s, %s)\n' \
      "$THREAD_NAME" "$THREAD_TURN" "$VENDOR" "$THREAD_ID" "$THREAD_MODE" >&2
  else
    printf 'omnilane: thread %s turn %s (%s session %s, %s)\n' \
      "$THREAD_NAME" "$THREAD_TURN" "$VENDOR" "$THREAD_ID" "$THREAD_MODE"
  fi
fi

secure_job_files() {
  find "$JOB_DIR" -type f -exec chmod 600 {} +
  if [[ -f "$JOB_WORKER" && ! -L "$JOB_WORKER" ]]; then
    chmod 400 "$JOB_WORKER"
  fi
}

sanitize_utf8() {
  local max="$1" drop_leading="${2:-0}"
  perl -MEncode -e '
    use strict;
    use warnings;
    binmode STDIN, ":raw";
    binmode STDOUT, ":raw";
    local $/;
    my $bytes = <STDIN> // "";
    my ($max, $drop_leading) = @ARGV;
    $bytes =~ s/\A[\x80-\xBF]+// if $drop_leading;
    my $text = Encode::decode("UTF-8", $bytes, Encode::FB_DEFAULT);
    my $encoded = Encode::encode("UTF-8", $text);
    while (length($encoded) > $max && length($text)) {
      $text =~ s/\A.//s;
      $encoded = Encode::encode("UTF-8", $text);
    }
    print $encoded;
  ' "$max" "$drop_leading"
}

completion_tail() {
  local path="$1" size=0 keep value="" sentinel=$'\001'
  local note=$'[truncated: leading output omitted]\n'
  local LC_ALL=C

  if [[ -f "$path" && ! -L "$path" ]]; then
    size="$(wc -c < "$path" 2>/dev/null | tr -d '[:space:]')" || return 1
    [[ "$size" =~ ^[0-9]+$ ]] || return 1
    if [[ "$size" -gt 2000 ]]; then
      keep=$((2000 - ${#note}))
      value="$({
        printf '%s' "$note"
        tail -c "$keep" "$path" | sanitize_utf8 "$keep" 1
        printf '%s' "$sentinel"
      })" || return 1
    else
      value="$({
        sanitize_utf8 2000 0 < "$path"
        printf '%s' "$sentinel"
      })" || return 1
    fi
    value="${value%"$sentinel"}"
  fi
  printf '%s' "$value"
}

write_completion_record() {
  local rc="$1" inbox="$OMNILANE_HOME/inbox"
  local final="$inbox/$JOB_ID.json" tmp="$inbox/.$JOB_ID.tmp.$$-$RANDOM"
  local tail_value finished old_umask write_rc=0 sentinel=$'\001' isolation_json=""

  prepare_inbox_store || return 1
  tail_value="$(completion_tail "$JOB_DIR/out.txt"; printf '%s' "$sentinel")" || return 1
  tail_value="${tail_value%"$sentinel"}"
  [[ "$GROK_WORK_UNCONFINED" -eq 0 ]] || isolation_json=',"isolation":"none"'
  finished="$(date -u +%FT%TZ)" || return 1
  old_umask="$(umask)"
  umask 077
  if [[ -n "$THREAD_NAME" ]]; then
    printf '{"job_id":"%s","lane":"%s","vendor":"%s","model":"%s","mode":"%s","workdir":"%s","foreman_session":"%s","thread":"%s","thread_turn":%s,"exit":%s,"finished":"%s","tail":"%s"%s}\n' \
      "$(json_escape "$JOB_ID")" "$(json_escape "$LANE")" "$(json_escape "$VENDOR")" \
      "$(json_escape "$MODEL")" "$(json_escape "$MODE")" "$(json_escape "$WORKDIR")" \
      "$(json_escape "$FOREMAN_SESSION")" "$(json_escape "$THREAD_NAME")" \
      "$THREAD_TURN_JSON" "$rc" "$(json_escape "$finished")" \
      "$(json_escape "$tail_value")" "$isolation_json" > "$tmp" || write_rc=$?
  else
    printf '{"job_id":"%s","lane":"%s","vendor":"%s","model":"%s","mode":"%s","workdir":"%s","foreman_session":"%s","exit":%s,"finished":"%s","tail":"%s"%s}\n' \
      "$(json_escape "$JOB_ID")" "$(json_escape "$LANE")" "$(json_escape "$VENDOR")" \
      "$(json_escape "$MODEL")" "$(json_escape "$MODE")" "$(json_escape "$WORKDIR")" \
      "$(json_escape "$FOREMAN_SESSION")" \
      "$rc" "$(json_escape "$finished")" "$(json_escape "$tail_value")" "$isolation_json" \
      > "$tmp" || write_rc=$?
  fi
  if [[ "$write_rc" -eq 0 && "$VENDOR" == "codex" ]]; then
    python3 "$OMNILANE_REPO/scripts/lib/codex_resume.py" receipt "$JOB_DIR" "$tmp" || true
  fi
  if [[ "$write_rc" -eq 0 ]] && ! json_file_round_trip_valid "$tmp"; then
    write_rc=1
  fi
  if [[ "$write_rc" -eq 0 ]]; then
    chmod 600 "$tmp" || write_rc=$?
  fi
  if [[ "$write_rc" -eq 0 ]]; then
    mv "$tmp" "$final" || write_rc=$?
  fi
  umask "$old_umask"
  # no -f: force-flag rm is blocked by some environments' destructive guards
  rm "$tmp" 2>/dev/null || true
  return "$write_rc"
}

finish_job() {
  # Once finalization starts, preserve its outcome and publish only once.
  # Otherwise HUP/TERM can re-enter while an atomic completion rename returns,
  # overwrite exit, advance a thread twice, or replay an already consumed record.
  # jobs cancel retains its bounded SIGKILL escalation for a stuck finalizer.
  if [[ "$BACKGROUND" == "1" ]]; then trap '' HUP TERM; fi
  local rc="$1"
  if [[ -n "$THREAD_NAME" ]]; then
    if [[ "$rc" -eq 0 ]]; then
      update_thread_state || rc=1
    elif [[ "$THREAD_MODE" == "resume" ]]; then
      append_thread_notice "omnilane: thread $THREAD_NAME could not be continued; stored $VENDOR session $THREAD_ID was preserved"
    fi
  fi
  if [[ "$VENDOR" == "codex" ]]; then
    python3 "$OMNILANE_REPO/scripts/lib/codex_resume.py" finalize "$JOB_DIR" "$rc" >&2 || true
  fi
  python3 "$OMNILANE_REPO/scripts/lib/prompt_transport.py" cleanup-job "$JOB_DIR" || true
  secure_job_files
  # Preserve early non-timeout results used by cancellation recovery if a stuck
  # finalizer needs SIGKILL. Whole-job timeout waits for the receipt attempt below.
  if [[ "$rc" -ne 124 ]]; then
    publish_exit_file "$JOB_DIR/exit" "$rc"
  fi
  if [[ "${OMNILANE_INBOX:-1}" != "0" ]]; then
    write_completion_record "$rc" >/dev/null || true
  fi
  # Publish timeout only after receipt finalization was attempted. Failures stay
  # best-effort and must not replace the job's exit code. The receipt reports the
  # result, not this controller's exit: observers needing quiescence must also
  # wait for the recorded PID to disappear after this function returns.
  if [[ "$rc" -eq 124 ]]; then
    publish_exit_file "$JOB_DIR/exit" "$rc"
  fi
  FINISHED_RC="$rc"
}

confirm_dispatch_model() {
  # Read the model the CLI reports for this job with the probe's own judgment.
  # A different model means this answer is not that row's work: withhold it,
  # fail the job, and let the row be refused until it is re-probed. Missing
  # model information or a helper error never fails the job.
  # mode-notice.txt is single-line public metadata; this note gets its own file.
  local rc="$1" verdict=0 kept="$JOB_DIR/out.txt.withheld" note="$JOB_DIR/model-confirmation.txt"
  [[ "$rc" -eq 0 ]] || return 0
  (umask 077; python3 "$OMNILANE_REPO/scripts/lib/dispatch_confirmation.py" record "$JOB_DIR" "$rc" \
    2> "$note") || verdict=$?
  [[ -s "$note" ]] || rm "$note" 2>/dev/null || true
  [[ "$verdict" -eq 3 ]] || return 0
  if [[ -f "$JOB_DIR/out.txt" ]]; then
    mv "$JOB_DIR/out.txt" "$kept" || true
  fi
  (umask 077; cat "$note" > "$JOB_DIR/out.txt") || true
  cat "$note" >&2 || true
  return 1
}

run_job() {
  local rc=0 entry_shell_options="$-"
  if ! write_current_pid_file "$JOB_DIR/pid"; then
    # Record the failure: a job with no PID and no exit reads as still starting.
    set -e
    finish_job 1
    [[ "$entry_shell_options" == *e* ]] || set +e
    return "$FINISHED_RC"
  fi
  set +e
  if [[ -n "$JOB_TIMEOUT" || "$BACKGROUND" == "1" ]]; then
    # Supervise every background tree so cancel reaches its descendants even
    # where GNU timeout would otherwise create a separate, untracked group.
    # No configured budget still means no deadline and job_timeout:null.
    OMNILANE_JOB_WORKER_REPO="$OMNILANE_REPO" \
      OMNILANE_JOB_WORKER_EXPECTED_SHA256="$JOB_WORKER_SHA256" \
      OMNILANE_JOB_SUPERVISED=1 OMNILANE_JOB_ID="$JOB_ID" \
      OMNILANE_JOB_LEFTOVERS_FILE="$JOB_DIR/leftovers" \
      OMNILANE_JOB_MARKER_HELPER="$OMNILANE_REPO/scripts/lib/job_marker.py" \
      perl "$JOB_SUPERVISOR" "${JOB_TIMEOUT:---no-deadline}" \
      "$JOB_WORKER_BASH" "$JOB_WORKER" "$VENDOR" "$MODE" "$WORKDIR" "$MODEL" "$EFFORT" \
      "$JOB_DIR/task.txt" "$JOB_DIR/out.txt"
  else
    OMNILANE_JOB_WORKER_REPO="$OMNILANE_REPO" \
      OMNILANE_JOB_WORKER_EXPECTED_SHA256="$JOB_WORKER_SHA256" \
      "$JOB_WORKER_BASH" "$JOB_WORKER" "$VENDOR" "$MODE" "$WORKDIR" "$MODEL" "$EFFORT" \
      "$JOB_DIR/task.txt" "$JOB_DIR/out.txt"
  fi
  rc=$?
  set -e
  if [[ "$CODEX_NONGIT_WORK" -eq 1 && "$rc" -eq 124 ]]; then
    echo "omnilane: Codex work in a non-Git directory timed out after ${JOB_TIMEOUT}s; the supervised process group was terminated" >&2
  elif [[ "$CODEX_NONGIT_AUTO_JOB_TIMEOUT" -eq 1 && "$rc" -eq 142 ]]; then
    # Equal implicit inner/outer deadlines can race. Only the automatic case is
    # normalized; an explicitly longer whole-job fuse must preserve status 142.
    echo "omnilane: Codex work in a non-Git directory timed out after ${TIMEOUT}s; the supervised process group was terminated" >&2
    rc=124
  fi
  confirm_dispatch_model "$rc" || rc=1
  finish_job "$rc"
  # Keep finalization strict, then let a foreground +e caller capture failure
  # and print the stored public output before returning the job status.
  [[ "$entry_shell_options" == *e* ]] || set +e
  return "$FINISHED_RC"
}

if [[ "$BACKGROUND" == "1" ]]; then
  # set -m gives the worker its own process group so it survives the caller's
  # exit and group-wide signals; traps persist a best-effort exit code so
  # jobs.sh never reports a killed worker as still running.
  set -m
  (umask 077; : > "$JOB_DIR/worker.log")
  (
    trap 'finish_job 129; exit 129' HUP
    trap 'finish_job 143; exit 143' TERM
    run_job
  ) < /dev/null > "$JOB_DIR/worker.log" 2>&1 &
  disown
  set +m
  echo "$JOB_ID"
  exit 0
fi

[[ -z "$GOAL_INTENT_REF" ]] || { echo "omnilane: goal intent requires background dispatch" >&2; exit 2; }
set +e; run_job; RC=$?; set -e
[[ "$GROK_WORK_UNCONFINED" -eq 0 ]] || grok_work_notice >&2
[[ -f "$JOB_DIR/out.txt" ]] && cat "$JOB_DIR/out.txt"
exit "$RC"
