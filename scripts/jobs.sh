#!/usr/bin/env bash
set -euo pipefail
# omnilane background-job helper.
# Native: jobs.sh [--json] complete-native JOB_ID COMPLETION.json
# Native pending cancellation records state only; the caller owns its agent.
# Usage: jobs.sh [--json] list | status JOB_ID | result JOB_ID | stats [--last N]
#        jobs.sh [--json] recommend [--last N] [--lane L] [--min-samples N]
#        jobs.sh wait JOB_ID [--timeout N]
#        jobs.sh send JOB_ID TEXT | watch JOB_ID | close JOB_ID
#        jobs.sh audit [--last N] [--json] | prune [--keep N] [--apply]

# Runtime-relative shared library.
# shellcheck disable=SC1091
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"
# shellcheck disable=SC1091
# shellcheck disable=SC1091
source "$OMNILANE_REPO/scripts/lib/grok-work.sh"
source "$OMNILANE_REPO/scripts/lib/live-protocol.sh"
JOBS="$OMNILANE_HOME/jobs"
THREADS="$OMNILANE_HOME/threads"
JOB_ID_PATTERN='^[0-9]{8}-[0-9]{6}-[0-9]+-[0-9]+$'
JSON_MODE=0
COMMAND="unknown"

die() {
  local rc="$1" message="$2"
  if [[ "$JSON_MODE" -eq 1 ]]; then
    printf '{"schema_version":1,"command":"%s","ok":false,"error":"%s"}\n' \
      "$(json_escape "$COMMAND")" "$(json_escape "$message")"
  else
    printf '%s\n' "$message" >&2
  fi
  exit "$rc"
}

USAGE_TEXT="usage: jobs.sh [--json] list [--lane L] [--vendor V] [--status running|done|dead|pending|cancelled|expired]|status ID|result ID|complete-native ID FILE|tail ID [--lines N]|send ID TEXT|watch ID|close ID|retry ID [--background]|resume ID [--background]|stats [--last N] [--lane L] [--vendor V]|recommend [--last N] [--lane L] [--min-samples N]|wait ID [--timeout N]|cancel ID|rm ID|threads [list] [--json]|threads show NAME [--json]|threads rm NAME|audit [--last N]|prune [--keep N] [--older-than DAYS] [--apply]|help"

usage() {
  die 2 "$USAGE_TEXT"
}

validate_job_store() {
  if [[ -L "$JOBS" || ( -e "$JOBS" && ! -d "$JOBS" ) ]]; then
    die 1 "unsafe jobs store path (want a real directory)"
  fi
}

select_job() {
  local id="${1:-}"
  [[ -n "$id" ]] || usage
  [[ "$id" =~ $JOB_ID_PATTERN ]] || {
    die 2 "invalid job id"
  }
  JOB_DIR="$JOBS/$id"
  # A job must be a real child directory, never a symlink outside the store.
  [[ -d "$JOB_DIR" && ! -L "$JOB_DIR" ]] || {
    die 1 "no such job"
  }
}

# Removed and pruned jobs go to the trash, never rm -rf: deleting them for good
# is the operator's decision. One directory per invocation, with a manifest.
TRASH_BATCH=""
trash_job_dir() {
  local job_dir="$1" id="${1##*/}"
  if [[ -z "$TRASH_BATCH" ]]; then
    TRASH_BATCH="${OMNILANE_TRASH_DIR:-$HOME/.Trash}/omnilane-jobs-$(date +%Y%m%d-%H%M%S)-$$"
    mkdir -p "$TRASH_BATCH" || return 1
  fi
  mv "$job_dir" "$TRASH_BATCH/$id" || return 1
  printf '%s\t%s\n' "$id" "$job_dir" >> "$TRASH_BATCH/manifest.tsv"
}

read_exit_code() {
  local path="$1" size value length
  RECORDED_EXIT=""
  [[ -f "$path" && ! -L "$path" ]] || return 1
  size="$(LC_ALL=C wc -c 2>/dev/null < "$path" | tr -d '[:space:]')" || return 2
  [[ "$size" =~ ^[0-9]+$ && "$size" -le 4 ]] || return 2
  value="$(cat "$path" 2>/dev/null)" || return 2
  length="${#value}"
  # Accept digits with either no terminator or exactly one trailing newline.
  [[ "$size" -eq "$length" || "$size" -eq $((length + 1)) ]] || return 2
  [[ "$value" =~ ^(0|[1-9][0-9]{0,2})$ && "$value" -le 255 ]] || return 2
  RECORDED_EXIT="$value"
}

read_public_metadata() {
  local path="$1" size value length
  local LC_ALL=C
  PUBLIC_METADATA=""
  [[ -f "$path" && ! -L "$path" ]] || return 1
  size="$(wc -c < "$path" | tr -d '[:space:]')" || return 2
  [[ "$size" =~ ^[0-9]+$ && "$size" -le 4096 ]] || return 2
  value="$(cat "$path")" || return 2
  length="${#value}"
  [[ "$length" -gt 0 ]] || return 2
  # Metadata is generated as one JSON line. Reject extra lines and terminal
  # controls instead of echoing corrupted local state to the user's terminal.
  [[ "$size" -eq "$length" || "$size" -eq $((length + 1)) ]] || return 2
  [[ "$value" != *$'\n'* ]] || return 2
  if grep -q '[[:cntrl:]]' < <(printf '%s' "$value"); then
    return 2
  fi
  PUBLIC_METADATA="$value"
}

print_mode_notice() {
  local path="$JOB_DIR/mode-notice.txt"
  [[ -e "$path" || -L "$path" ]] || return 0
  if read_public_metadata "$path"; then
    printf '%s\n' "$PUBLIC_METADATA"
  fi
}

valid_utf8() {
  command -v iconv >/dev/null 2>&1 || return 1
  printf '%s' "$1" | iconv -f UTF-8 -t UTF-8 >/dev/null 2>&1
}

print_isolation_notice() {
  read_public_metadata "$JOB_DIR/meta.json" || return 0
  if [[ "$PUBLIC_METADATA" == *'"isolation":"none"'* ]]; then
    grok_work_notice
  fi
  return 0
}

read_job_pid() {
  local path="$1" size value length
  local LC_ALL=C
  RECORDED_PID=""
  [[ -f "$path" && ! -L "$path" ]] || return 1
  # 2>/dev/null before < : the file can vanish between the check above and
  # these reads (a job being removed mid-wait). Redirections apply left to
  # right, so stderr is already silenced when the open fails; the failure is
  # classified by the caller and the noise must not leak into captured output.
  size="$(wc -c 2>/dev/null < "$path" | tr -d '[:space:]')" || return 2
  [[ "$size" =~ ^[0-9]+$ && "$size" -le 11 ]] || return 2
  value="$(cat "$path" 2>/dev/null)" || return 2
  length="${#value}"
  [[ "$size" -eq "$length" || "$size" -eq $((length + 1)) ]] || return 2
  [[ "$value" =~ ^[1-9][0-9]{0,9}$ ]] || return 2
  RECORDED_PID="$value"
}

# For probes that send no signal: an older job keeps its kill -0 answer.
# 0 alive, 1 dead, 2 cannot tell (see PID_DOUBT), 3 invalid start file.
recorded_pid_state() {
  local rc=0
  recorded_pid_identity "$1" "$2" || rc=$?
  case "$rc" in
    4) older_pid_state "$2" ;;
    5) return 1 ;;
    *) return "$rc" ;;
  esac
}

pid_doubt_reason() {
  case "$PID_DOUBT" in
    ticks) printf 'its start ticks in /proc cannot be read here' ;;
    second) printf 'its start time is one second away from the recorded one' ;;
    *) printf 'ps is blocked here' ;;
  esac
}

ps_unusable_message() { # pid, jobs subcommand, job id
  local flag=-TERM
  if [[ "$PID_DOUBT" == second ]]; then
    [[ "$2" != close ]] || flag=-USR1
    printf 'job %s was started by an older omnilane, and the start time of PID %s is one second away from the recorded one. On Linux a corrected system clock can cause that, but so can another process that reused the PID, so no signal was sent and nothing was removed. Check it with: ps -o lstart=,command= -p %s. If it is this job'"'"'s worker, you can stop it by hand with: kill %s %s. If it is not, leave that process alone: the worker is gone, and you can move the job directory to the trash.' \
      "$3" "$1" "$1" "$flag" "$1"
    return 0
  fi
  printf 'cannot confirm that PID %s is still this job'"'"'s process because %s. This does not mean the process is dead, and no signal was sent. A sandbox usually causes this; rerun jobs %s outside the sandbox (from a normal terminal, or by approving the unsandboxed run): omnilane jobs %s %s' "$1" "$(pid_doubt_reason)" "$2" "$2" "$3"
}

# Only a live PID with a start file of its own differs from a process that is gone.
note_pid_mismatch() { # pid file, pid
  [[ -e "$1.start" ]] && kill -0 "$2" 2>/dev/null || return 0
  printf 'omnilane: PID %s is running, but its start time differs from the one recorded for this job, so it is treated as another process and was left alone. If you expected this job to be alive, compare: ps -o lstart=,command= -p %s with %s.start\n' "$2" "$2" "$1" >&2
}

# A live PID with a start file that cannot be read may still be this job's worker,
# so nothing may treat it as finished. Only a person can tell it from a reused PID.
invalid_start_message() { # job id, job directory, pid, what was done
  printf 'job %s has an invalid start time file, so PID %s cannot be confirmed as its worker and %s. Check it with: ps -o lstart=,command= -p %s. If it is this job'"'"'s worker, stop it by hand with: kill -TERM %s. If it is not, leave that process alone: the worker is gone, and you can move %s to the trash.' \
    "$1" "$3" "$4" "$3" "$3" "$2"
}

older_job_message() { # job id, pid, signal flag
  printf 'job %s was started by an older omnilane that recorded no process start time, so PID %s cannot be confirmed as its worker and no signal was sent. Check it with: ps -o lstart=,command= -p %s. If it is this job'"'"'s worker, stop it by hand with: kill %s %s. If it is not, leave that process alone: the worker is gone, and you can move %s to the trash.' \
    "$1" "$2" "$2" "$3" "$2" "$JOB_DIR"
}

cancel_report() { # outcome, exit code or null, text
  if [[ "$JSON_MODE" -eq 1 ]]; then
    printf '{"schema_version":1,"command":"cancel","ok":true,"job":{"id":"%s","outcome":"%s","exit_code":%s}}\n' \
      "$(json_escape "$CANCEL_JOB_ID")" "$1" "$2"
  else
    printf '%s\n' "$3"
  fi
  exit 0
}

# A refused or failed cancel records no exit status. CANCEL_SIGNAL_SENT tells a
# refusal before any signal from a failure after kill(2) accepted TERM.
CANCEL_SIGNAL_SENT=false
cancel_term_prefix() { # original successful-delivery suffix
  if [[ "$CANCEL_SIGNAL_SENT" == true ]]; then
    printf 'TERM was sent%s' "$1"
  else
    printf 'TERM could not be delivered to process group %s of job %s' "$cancel_grp" "$CANCEL_JOB_ID"
  fi
}

cancel_refuse() { # code, pid, reason
  if [[ "$JSON_MODE" -eq 1 ]]; then
    printf '{"schema_version":1,"command":"cancel","ok":false,"code":"%s","signal_sent":%s,"reason":"%s","job":{"id":"%s","pid":%s}}\n' \
      "$1" "$CANCEL_SIGNAL_SENT" "$(json_escape "$3")" "$(json_escape "$CANCEL_JOB_ID")" "$2"
  else
    printf '%s\n' "$3" >&2
  fi
  exit 1
}

# A foreground dispatch without the job supervisor runs in its caller's process
# group, so signalling that group would stop the caller and its other work too.
# The group is signalled only when dispatch marked the job as supervised and every
# process in the group descends from the recorded PID; anything else is refused.
cancel_group_check() { # pid -> 0 with CANCEL_GROUP set, or CANCEL_REFUSAL_{CODE,REASON}
  local pid="$1" marker="$JOB_DIR/supervised" listing rc=0 verdict
  CANCEL_GROUP=""; CANCEL_REFUSAL_CODE=""; CANCEL_REFUSAL_REASON=""; CANCEL_GROUP_CHANGE=""
  if [[ -L "$marker" || ! -f "$marker" ]] || [[ "$(cat "$marker" 2>/dev/null)" != "1" ]]; then
    CANCEL_GROUP_CHANGE="its supervisor marker is gone"
    CANCEL_REFUSAL_CODE="unsupervised"
    CANCEL_REFUSAL_REASON="$(printf 'job %s runs without the job supervisor (a foreground dispatch without --job-timeout, or a job started by an older omnilane that wrote no supervisor marker), so its worker PID %s shares a process group with whatever started it and no signal was sent. End the job from its caller.' "$CANCEL_JOB_ID" "$pid")"
    return 1
  fi
  # A perl that cannot run leaves ps without a limit, so that counts as a failed listing.
  listing="$(LC_ALL=C perl -e '$SIG{ALRM} = "DEFAULT"; alarm shift; exec { $ARGV[0] } @ARGV; exit 126' \
    "$PS_QUERY_LIMIT" ps -axo pid=,ppid=,pgid= 2>/dev/null)" || rc=$?
  verdict=""
  # A process group of 0 would make kill -0 signal this command's own group, so only
  # positive PIDs and groups are read; listing order keeps the outsider list stable.
  [[ "$rc" -ne 0 ]] || verdict="$(printf '%s\n' "$listing" | PID="$pid" awk '
    $1 ~ /^[1-9][0-9]*$/ && $2 ~ /^[0-9]+$/ {
      seen[$1] = 1
      if ($3 ~ /^[1-9][0-9]*$/) { parent[$1] = $2; group[$1] = $3; order[++n] = $1 }
    }
    END {
      target = ENVIRON["PID"]
      if (!(target in seen)) { print "unlisted"; exit }
      if (!(target in group)) { print "no-group"; exit }
      g = group[target]; outsiders = ""
      for (i = 1; i <= n; i++) {
        p = order[i]
        if (group[p] != g) continue
        q = p; steps = 0
        while (q != target && (q in parent) && q > 1 && steps < 100000) { q = parent[q]; steps++ }
        if (q != target) outsiders = outsiders " " p
      }
      if (outsiders != "") print "shared " g outsiders; else print "own " g
    }')"
  case "$verdict" in
    own\ *)
      CANCEL_GROUP="${verdict#own }"
      CANCEL_GROUP_CHANGE="the worker is now in process group $CANCEL_GROUP"
      return 0 ;;
    shared\ *)
      set -- $verdict
      CANCEL_GROUP_CHANGE="PID${verdict#shared $2} in it are not part of this job"
      CANCEL_REFUSAL_CODE="shared-process-group"
      CANCEL_REFUSAL_REASON="$(printf 'job %s worker PID %s is in process group %s together with processes that are not part of this job (PID%s), so signalling the group would stop them too and no signal was sent. End the job from its caller.' "$CANCEL_JOB_ID" "$pid" "$2" "${verdict#shared $2}")"
      return 1 ;;
    unlisted)
      # The listing worked but does not show the worker; the caller tells a worker
      # that exited just now from one ps cannot see.
      CANCEL_REFUSAL_CODE="worker-unlisted"
      CANCEL_REFUSAL_REASON="$(printf 'the process list does not show job %s worker PID %s, but the worker is not confirmed gone, so no signal was sent. End the job from its caller.' "$CANCEL_JOB_ID" "$pid")"
      return 1 ;;
    no-group)
      CANCEL_GROUP_CHANGE="ps now reports no usable process group for the worker"
      CANCEL_REFUSAL_CODE="invalid-process-group"
      CANCEL_REFUSAL_REASON="$(printf 'ps reports no usable process group for job %s worker PID %s (0 or missing), and signalling group 0 would reach this command'"'"'s own group, so no signal was sent. End the job from its caller.' "$CANCEL_JOB_ID" "$pid")"
      return 1 ;;
    *)
      CANCEL_REFUSAL_CODE="process-list-unavailable"
      CANCEL_REFUSAL_REASON="$(printf 'cannot list processes to confirm that the process group of job %s worker PID %s holds only this job, so no signal was sent. A sandbox usually causes this; rerun jobs cancel outside the sandbox: omnilane jobs cancel %s' "$CANCEL_JOB_ID" "$pid" "$CANCEL_JOB_ID")"
      return 1 ;;
  esac
}

# One pass over the job's files; read_cli_job_state decides whether its answer stands.
read_cli_job_state_once() {
  local directory="$1" pid_state=0
  JOB_STATE="running"
  JOB_STATE_EXIT="null"
  JOB_STATE_REASON=""
  # A recorded exit wins over PID observations. Reads never synthesize one.
  if [[ -e "$directory/exit" || -L "$directory/exit" ]]; then
    if read_exit_code "$directory/exit"; then
      JOB_STATE="done"
      JOB_STATE_EXIT="$RECORDED_EXIT"
    else
      JOB_STATE="invalid"
      JOB_STATE_REASON="invalid recorded exit status"
    fi
    return 0
  fi
  # No PID can be the startup window before the worker publishes its identity.
  if [[ -e "$directory/pid" || -L "$directory/pid" ]]; then
    if ! read_job_pid "$directory/pid"; then
      JOB_STATE="dead"
      JOB_STATE_REASON="invalid pid metadata"
    else
      recorded_pid_state "$directory/pid" "$RECORDED_PID" || pid_state=$?
      case "$pid_state" in
        1)
          JOB_STATE="dead"
          JOB_STATE_REASON="worker gone, no exit recorded"
          note_pid_mismatch "$directory/pid" "$RECORDED_PID" ;;
        2)
          JOB_STATE="unknown"
          case "$PID_DOUBT" in
            ticks) JOB_STATE_REASON="start ticks unreadable" ;;
            second) JOB_STATE_REASON="start time one second off" ;;
            *) JOB_STATE_REASON="ps blocked" ;;
          esac
          echo "omnilane: $(ps_unusable_message "$RECORDED_PID" status "${directory##*/}")" >&2 ;;
        3)
          JOB_STATE="unknown"
          JOB_STATE_REASON="invalid start time file"
          echo "omnilane: $(invalid_start_message "${directory##*/}" "$directory" "$RECORDED_PID" "this job is not treated as finished")" >&2 ;;
      esac
    fi
  fi
  return 0
}

# A pass reads exit, then pid, then checks the worker. Between those reads the job
# can be moved to the trash, or record its exit and end, and the pass then answers
# dead or invalid. That answer stands only once nothing it read has changed: a
# recorded exit wins, a removed directory is reported as removed, and a pid file
# gone from a job that is still there is read again as the startup window.
read_cli_job_state() {
  local directory="$1" attempt
  for ((attempt = 1; attempt <= 3; attempt++)); do
    read_cli_job_state_once "$directory"
    case "$JOB_STATE" in dead|invalid) ;; *) return 0 ;; esac
    if [[ ! -d "$directory" || -L "$directory" ]]; then
      JOB_STATE="removed"
      JOB_STATE_EXIT="null"
      JOB_STATE_REASON="job disappeared while reading its state"
      return 0
    fi
    if [[ -e "$directory/exit" || -L "$directory/exit" ]]; then
      [[ "$JOB_STATE" == "dead" ]] || return 0
    elif [[ "$JOB_STATE" == "dead" ]] && [[ -e "$directory/pid" || -L "$directory/pid" ]]; then
      return 0
    fi
  done
  return 0
}

is_native_job() {
  local directory="$1"
  [[ -e "$directory/native.json" || -L "$directory/native.json" ||
     -e "$directory/native.lock" || -L "$directory/native.lock" ]]
}

read_job_state() {
  local directory="$1" observation
  if is_native_job "$directory"; then
    observation="$(python3 "$OMNILANE_REPO/scripts/lib/native.py" job --home "$OMNILANE_HOME" read-state "${directory##*/}")" || die 1 "invalid native state"
    IFS=$'\t' read -r JOB_STATE JOB_STATE_EXIT JOB_STATE_REASON <<< "$observation"
  else
    read_cli_job_state "$directory"
  fi
}

load_job_vendor() {
  local session_mode_re='"session_mode":"(live|single-shot)"'
  if ! read_public_metadata "$JOB_DIR/meta.json" || ! parse_stats_metadata "$PUBLIC_METADATA"; then
    die 1 "job metadata is not safely readable"
  fi
  JOB_VENDOR="$STATS_VENDOR"
  JOB_SESSION_MODE=""
  if [[ "$PUBLIC_METADATA" =~ $session_mode_re ]]; then
    JOB_SESSION_MODE="${BASH_REMATCH[1]}"
  elif [[ "$JOB_VENDOR" == "claude" ]]; then
    # Compatibility with live jobs created before session_mode metadata.
    JOB_SESSION_MODE="live"
  else
    JOB_SESSION_MODE="single-shot"
  fi
}

require_live_job() {
  local action="${1:-}"
  load_job_vendor
  live_vendor_capable "$JOB_VENDOR" ||
    die 1 "job vendor '$JOB_VENDOR' is not live-capable (live vendors: $(live_capable_vendors)); it runs in single-shot mode"
  [[ "$JOB_SESSION_MODE" == "live" ]] ||
    die 1 "job vendor '$JOB_VENDOR' was dispatched in single-shot mode"
  if [[ "$action" == "send" && "$JOB_VENDOR" == "grok" ]]; then
    echo "note: Grok send cancels an active turn before starting the new prompt; conversation context survives, but in-progress work is lost"
  fi
}

wait_for_live_ready() {
  local deadline=$((SECONDS + 5))
  while [[ ! -f "$JOB_DIR/inbox.ready" ]]; do
    if [[ -e "$JOB_DIR/exit" || -L "$JOB_DIR/exit" ]]; then
      die 1 "job is no longer accepting live messages"
    fi
    if [[ "$SECONDS" -ge "$deadline" ]]; then
      die 124 "live inbox did not become ready within 5s"
    fi
    sleep 0.1
  done
  [[ ! -L "$JOB_DIR/inbox.ready" ]] || die 1 "unsafe live inbox readiness path"
  [[ -p "$JOB_DIR/inbox.fifo" && ! -L "$JOB_DIR/inbox.fifo" ]] || die 1 "live inbox FIFO is unavailable"
}

write_fifo_with_timeout() {
  local fifo="$1" payload="$2" writer_pid deadline rc
  (
    printf '%s\n' "$payload" > "$fifo"
  ) &
  writer_pid=$!
  deadline=$((SECONDS + 5))
  while kill -0 "$writer_pid" 2>/dev/null; do
    if [[ "$SECONDS" -ge "$deadline" ]]; then
      kill -TERM "$writer_pid" 2>/dev/null || true
      wait "$writer_pid" 2>/dev/null || true
      return 124
    fi
    sleep 0.1
  done
  set +e
  wait "$writer_pid"
  rc=$?
  set -e
  return "$rc"
}

parse_stats_metadata() {
  local value="$1"
  local metadata_re='^\{"lane":"([a-z][a-z0-9-]*)","vendor":"('"$OMNILANE_VENDOR_ALT"')"(,|})'
  STATS_LANE=""
  STATS_VENDOR=""
  [[ "$value" =~ $metadata_re ]] || return 1
  STATS_LANE="${BASH_REMATCH[1]}"
  STATS_VENDOR="${BASH_REMATCH[2]}"
}

parse_audit_metadata() {
  local value="$1" current_re legacy_re native_re
  # Optional generated recovery summary; the detailed attempts are a separate
  # artifact. Remove only this exact bounded suffix before the existing check.
  local recovery_re=',"attempt":[12],"reason_class":(null|"transport-interrupted"),"transport_reason":(null|"upstream_eof"|"upstream_error"),"elapsed_seconds":[0-9]+\}$'
  if [[ "$value" =~ $recovery_re ]]; then
    value="${value%"${BASH_REMATCH[0]}"}}"
  fi
  local json_string='([^"\\]|\\["\\/bfnrt]|\\u[0-9a-fA-F]{4})*'
  current_re="^\\{\"lane\":\"[a-z][a-z0-9-]*\",\"vendor\":\"(${OMNILANE_VENDOR_ALT})\",\"session_mode\":\"(live|single-shot)\",\"idle_timeout\":(0|[1-9][0-9]*),\"model\":\"${json_string}\",\"effort\":\"${json_string}\",\"timeout\":(0|[1-9][0-9]*),\"job_timeout\":(null|0|[1-9][0-9]*),\"mode\":\"(advise|work|sysops)\",\"workdir\":\"${json_string}\",\"foreman_session\":\"${json_string}\",(\"thread\":\"${json_string}\",\"thread_turn\":[1-9][0-9]*,)?\"candidate\":\"[1-9][0-9]*/[1-9][0-9]*\",\"started\":\"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\"(,\"executor\":\"cli\",\"executor_reason\":\"${json_string}\")?(,\"isolation\":\"none\")?(,\"worker_interpreter_path\":\"${json_string}\",\"worker_interpreter_version\":\"${json_string}\",(\"job_worker_source_path\":\"${json_string}\",\"job_worker_source_sha256\":\"[0-9a-f]{64}\",\"job_worker_path\":\"${json_string}\",)?\"job_worker_sha256\":\"[0-9a-f]{64}\")?\\}$"
  # A native handoff has no worker, timeout or candidate of its own.
  native_re="^\\{\"lane\":\"[a-z][a-z0-9-]*\",\"vendor\":\"(${OMNILANE_VENDOR_ALT})\",\"model\":\"${json_string}\",\"effort\":\"${json_string}\",\"mode\":\"(advise|work|sysops)\",\"workdir\":\"${json_string}\",\"executor\":\"native\",\"executor_reason\":\"${json_string}\",\"aa_policy_code\":\"${json_string}\",\"aa_effective_ceiling\":(null|0|[1-9][0-9]*),\"started\":\"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\",\"session_mode\":\"native\"\\}$"
  legacy_re="^\\{\"lane\":\"[a-z][a-z0-9-]*\",\"vendor\":\"(${OMNILANE_VENDOR_ALT})\",\"model\":\"${json_string}\",\"effort\":\"${json_string}\",\"timeout\":(0|[1-9][0-9]*),\"job_timeout\":(null|0|[1-9][0-9]*),\"mode\":\"(advise|work|sysops)\",\"workdir\":\"${json_string}\",(\"foreman_session\":\"${json_string}\",)?\"candidate\":\"[1-9][0-9]*/[1-9][0-9]*\",\"started\":\"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\"\\}$"
  AUDIT_METADATA_NATIVE=0
  if [[ "$value" =~ $native_re ]]; then
    AUDIT_METADATA_NATIVE=1
    return 0
  fi
  [[ "$value" =~ $current_re || "$value" =~ $legacy_re ]]
}

print_stat_counts() {
  local label="$1"
  shift
  [[ $# -gt 0 ]] || return 0
  printf '%s\n' "$@" | LC_ALL=C sort | uniq -c | while read -r count value; do
    printf '%s %s %s\n' "$label" "$value" "$count"
  done
}

json_stat_counts() {
  local first=1 value count
  [[ $# -gt 0 ]] || { printf '[]'; return 0; }
  printf '['
  while read -r count value; do
    [[ "$first" -eq 1 ]] || printf ','
    first=0
    printf '{"name":"%s","count":%s}' "$(json_escape "$value")" "$count"
  done < <(printf '%s\n' "$@" | LC_ALL=C sort | uniq -c)
  printf ']'
}

build_recommendation_rows() {
  local minimum="$1"
  shift
  [[ $# -gt 0 ]] || return 0
  printf '%s\n' "$@" | awk -F '\t' -v minimum="$minimum" '
    {
      key = $1 SUBSEP $2
      samples[key]++
      if ($3 == 0) succeeded[key]++
      else failed[key]++
    }
    END {
      for (key in samples) {
        split(key, parts, SUBSEP)
        rate = int((succeeded[key] * 100) / samples[key])
        eligible = samples[key] >= minimum ? 1 : 0
        printf "%s\t%d\t%d\t%d\t%s\t%d\t%d\n", \
          parts[1], eligible, rate, samples[key], parts[2], \
          succeeded[key] + 0, failed[key] + 0
      }
    }
  ' | LC_ALL=C sort -t $'\t' -k1,1 -k2,2nr -k3,3nr -k4,4nr -k5,5
}

recommendations_json() {
  local rows="$1"
  [[ -n "$rows" ]] || { printf '[]'; return 0; }
  printf '%s\n' "$rows" | awk -F '\t' '
    function close_lane( status, recommendation) {
      if (current == "") return
      status = recommended == "" ? "insufficient_data" : "ready"
      recommendation = recommended == "" ? "null" : "\"" recommended "\""
      printf "],\"status\":\"%s\",\"recommended_vendor\":%s}", status, recommendation
    }
    BEGIN { printf "["; current = ""; first_lane = 1 }
    {
      if ($1 != current) {
        close_lane()
        if (!first_lane) printf ","
        first_lane = 0
        current = $1
        first_candidate = 1
        recommended = ""
        printf "{\"lane\":\"%s\",\"candidates\":[", current
      }
      if (!first_candidate) printf ","
      first_candidate = 0
      eligible = $2 == 1 ? "true" : "false"
      printf "{\"vendor\":\"%s\",\"samples\":%d,\"succeeded\":%d,\"failed\":%d,\"success_rate\":%d,\"eligible\":%s}", \
        $5, $4, $6, $7, $3, eligible
      if (recommended == "" && $2 == 1) recommended = $5
    }
    END { close_lane(); printf "]" }
  '
}

print_recommendations() {
  local rows="$1" minimum="$2"
  [[ -n "$rows" ]] || return 0
  printf '%s\n' "$rows" | awk -F '\t' -v minimum="$minimum" '
    $1 != current {
      current = $1
      if ($2 == 1) {
        printf "recommend lane=%s vendor=%s success_rate=%d%% samples=%d succeeded=%d failed=%d\n", \
          $1, $5, $3, $4, $6, $7
      } else {
        printf "recommend lane=%s status=insufficient_data min_samples=%d\n", $1, minimum
      }
    }
    {
      eligible = $2 == 1 ? "yes" : "no"
      printf "candidate lane=%s vendor=%s success_rate=%d%% samples=%d succeeded=%d failed=%d eligible=%s\n", \
        $1, $5, $3, $4, $6, $7, eligible
    }
  '
}

path_mode() {
  if stat -f '%Lp' "$1" >/dev/null 2>&1; then
    stat -f '%Lp' "$1"
  else
    stat -c '%a' "$1"
  fi
}

args=()
for arg in "$@"; do
  if [[ "$arg" == "--json" ]]; then
    [[ "$JSON_MODE" -eq 0 ]] || usage
    JSON_MODE=1
  else
    args+=("$arg")
  fi
done
# ${args[@]} with zero remaining arguments is an unbound-variable error under
# set -u on Bash 3.2; a bare `jobs.sh` must reach usage, not crash.
set -- ${args[@]+"${args[@]}"}
COMMAND="${1:-unknown}"

# Native jobs have no shell worker PID. Intercept mutations and unsupported
# CLI lifecycle operations. Wait polls the same locked native observation below.
# Python validates the store, job ID, lock and record before any transition.
if [[ "$COMMAND" != "wait" ]] && { [[ "$COMMAND" == "complete-native" ]] ||
   { [[ "${2:-}" =~ $JOB_ID_PATTERN ]] && is_native_job "$JOBS/${2}"; }; }; then
  case "$COMMAND" in
    complete-native) [[ $# -eq 3 ]] || usage ;;
    status|result|cancel) [[ $# -eq 2 ]] || usage ;;
    *) die 2 "native job supports status, result, wait, cancel and complete-native; caller owns agent lifecycle" ;;
  esac
  native_args=(job --home "$OMNILANE_HOME")
  [[ "$JSON_MODE" -eq 0 ]] || native_args+=(--json)
  exec python3 "$OMNILANE_REPO/scripts/lib/native.py" "${native_args[@]}" "$@"
fi
if [[ "$JSON_MODE" -eq 1 ]]; then
  case "$COMMAND" in
    list|status|result|stats|recommend|audit|threads|cancel) ;;
    wait) die 2 "jobs wait has no --json mode (in any position): run 'omnilane jobs wait ID [--timeout N]', which prints 'done exit=N' and exits with the job's status (124 timeout, 125 dead worker), or poll 'omnilane jobs --json status ID'" ;;
    *) usage ;;
  esac
fi

validate_job_store

case "${1:-}" in
  help|--help|-h)
    [[ "$JSON_MODE" -eq 0 && $# -eq 1 ]] || usage
    echo "$USAGE_TEXT" ;;
  threads)
    thread_action="${2:-list}"
    case "$thread_action" in
      list)
        [[ $# -eq 1 || ( $# -eq 2 && "$2" == "list" ) ]] || usage
        if [[ -L "$THREADS" || ( -e "$THREADS" && ! -d "$THREADS" ) ]]; then
          die 1 "unsafe thread store path"
        fi
        thread_names=()
        if [[ -d "$THREADS" ]]; then
          for thread_path in "$THREADS"/*.json; do
            [[ -e "$thread_path" || -L "$thread_path" ]] || continue
            thread_name="${thread_path##*/}"
            thread_name="${thread_name%.json}"
            omnilane_valid_thread_name "$thread_name" || die 1 "invalid thread state filename"
            read_thread_state "$thread_path" "$thread_name" || die 1 "thread $thread_name state is not safely readable"
            thread_names+=("$thread_name")
          done
        fi
        if [[ "$JSON_MODE" -eq 1 ]]; then
          printf '{"schema_version":1,"command":"threads","ok":true,"threads":['
          thread_first=1
          if [[ "${#thread_names[@]}" -gt 0 ]]; then
            while IFS= read -r thread_name; do
              read_thread_state "$THREADS/$thread_name.json" "$thread_name" \
                || die 1 "thread $thread_name state is not safely readable"
              [[ "$thread_first" -eq 1 ]] || printf ','
              thread_first=0
              cat "$THREADS/$thread_name.json"
            done < <(printf '%s\n' "${thread_names[@]}" | LC_ALL=C sort)
          fi
          printf ']}\n'
        else
          printf 'name\tvendor\tmodel\tturns\tupdated\tlast_job\n'
          if [[ "${#thread_names[@]}" -gt 0 ]]; then
            while IFS= read -r thread_name; do
              read_thread_state "$THREADS/$thread_name.json" "$thread_name" \
                || die 1 "thread $thread_name state is not safely readable"
              printf '%s\t%s\t%s\t%s\t%s\t%s\n' \
                "$THREAD_STATE_NAME" "$THREAD_STATE_VENDOR" "$THREAD_STATE_MODEL" \
                "$THREAD_STATE_TURNS" "$THREAD_STATE_UPDATED" "$THREAD_STATE_LAST_JOB_ID"
            done < <(printf '%s\n' "${thread_names[@]}" | LC_ALL=C sort)
          fi
        fi
        ;;
      show)
        [[ $# -eq 3 ]] || usage
        thread_name="$3"
        omnilane_valid_thread_name "$thread_name" || die 2 "invalid thread name"
        thread_path="$THREADS/$thread_name.json"
        read_thread_state "$thread_path" "$thread_name" || die 1 "no safely readable thread '$thread_name'"
        if [[ "$JSON_MODE" -eq 1 ]]; then
          printf '{"schema_version":1,"command":"threads show","ok":true,"thread":'
          cat "$thread_path"
          printf '}\n'
        else
          cat "$thread_path"
        fi
        ;;
      rm)
        [[ "$JSON_MODE" -eq 0 && $# -eq 3 ]] || usage
        thread_name="$3"
        omnilane_valid_thread_name "$thread_name" || die 2 "invalid thread name"
        thread_path="$THREADS/$thread_name.json"
        read_thread_state "$thread_path" "$thread_name" || die 1 "no safely readable thread '$thread_name'"
        rm "$thread_path"
        echo "removed thread $thread_name (vendor session preserved)"
        ;;
      *) usage ;;
    esac
    ;;
  send)
    [[ "$JSON_MODE" -eq 0 && $# -eq 3 ]] || usage
    select_job "$2"
    require_live_job send
    wait_for_live_ready
    if [[ "${FOREMAN_SESSION+x}" == "x" ]]; then
      foreman_value="$FOREMAN_SESSION"
    else
      foreman_value="${foreman_session-}"
    fi
    SEND_RAW="$3"
    if [[ "$SEND_RAW" == "-" ]]; then SEND_RAW="$(cat; printf .)"; SEND_RAW="${SEND_RAW%.}"; fi
    SEND_PLAN="$(umask 077; mktemp "${TMPDIR:-/tmp}/omnilane-send.XXXXXX")"
    trap '[[ ! -s "$SEND_PLAN" ]] || python3 "$OMNILANE_REPO/scripts/lib/prompt_transport.py" cleanup "$SEND_PLAN"; rm -f "$SEND_PLAN"' EXIT
    printf '%s' "$SEND_RAW" | python3 -c '
import json,sys,os,uuid
from pathlib import Path
sys.path.insert(0,sys.argv[1]+"/scripts/lib")
import prompt_transport as t
job=Path(sys.argv[2])
try:
 meta=json.loads((job/"meta.json").read_text())
 route=[meta.get(k) for k in ("vendor","mode","workdir")]
 # An incomplete route cannot stage: send inline as before, or refuse.
 staged=all(isinstance(v,str) and v for v in route)
 p=t.plan(sys.stdin.buffer.read(t.MAX_TASK_BYTES+1),route[0] if staged else sys.argv[3],route[1] if staged else "","live",route[2] if staged else ".",prefix=0,stage=staged)
 print(json.dumps(p))
except (OSError,ValueError,AttributeError,TypeError) as e:
 print("omnilane: "+str(e).replace("\n"," "),file=sys.stderr);sys.exit(2)
' "$OMNILANE_REPO" "$JOB_DIR" "$JOB_VENDOR" > "$SEND_PLAN" || exit 2
    SEND_TEXT="$SEND_RAW"
    if [[ "$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["delivery"])' "$SEND_PLAN")" == "file" ]]; then
      SEND_TEXT="$(python3 "$OMNILANE_REPO/scripts/lib/prompt_transport.py" deliver "$SEND_PLAN"; printf .)"
      SEND_TEXT="${SEND_TEXT%.}"
    fi
    payload="$(live_encode_message "$JOB_VENDOR" "$2" "$foreman_value" "$SEND_TEXT")"
    set +e
    write_fifo_with_timeout "$JOB_DIR/inbox.fifo" "$payload"
    send_rc=$?
    set -e
    [[ "$send_rc" -eq 0 ]] || die "$send_rc" "send timed out or failed; the live worker may be gone"
    # A unique private receipt lets the controller clean every accepted message.
    SEND_RECEIPT="$(python3 -c '
import os,sys,tempfile
from pathlib import Path
fd,path=tempfile.mkstemp(prefix="brief-message-",suffix=".json",dir=sys.argv[1])
try:
 with os.fdopen(fd,"wb") as f:
  f.write(Path(sys.argv[2]).read_bytes());f.flush();os.fsync(f.fileno())
except BaseException:
 os.unlink(path);raise
print(path)
' "$JOB_DIR" "$SEND_PLAN")"
    rm -f "$SEND_PLAN"
    trap - EXIT
    if [[ -e "$JOB_DIR/exit" ]]; then python3 "$OMNILANE_REPO/scripts/lib/prompt_transport.py" cleanup "$SEND_RECEIPT"; fi
    echo "sent $2"
    ;;
  watch)
    [[ "$JSON_MODE" -eq 0 && $# -eq 2 ]] || usage
    select_job "$2"
    require_live_job
    events_path="$JOB_DIR/events.jsonl"
    watch_deadline=$((SECONDS + 5))
    while [[ ! -f "$events_path" ]]; do
      if [[ -e "$JOB_DIR/exit" || -L "$JOB_DIR/exit" ]]; then
        die 1 "job has no live event stream"
      fi
      [[ "$SECONDS" -lt "$watch_deadline" ]] || die 124 "live event stream did not appear within 5s"
      sleep 0.1
    done
    [[ ! -L "$events_path" ]] || die 1 "unsafe live event path"
    if [[ -e "$JOB_DIR/exit" || -L "$JOB_DIR/exit" ]]; then
      cat "$events_path"
    else
      tail -n +1 -f -- "$events_path"
    fi
    ;;
  close)
    [[ "$JSON_MODE" -eq 0 && $# -eq 2 ]] || usage
    select_job "$2"
    require_live_job
    if [[ -e "$JOB_DIR/exit" || -L "$JOB_DIR/exit" ]]; then
      read_exit_code "$JOB_DIR/exit" || die 1 "invalid recorded exit status"
      echo "already closed (exit $RECORDED_EXIT)"
      exit "$RECORDED_EXIT"
    fi
    holder_path="$JOB_DIR/inbox.holder.pid"
    holder_rc=0
    read_job_pid "$holder_path" || holder_rc=$?
    # A read failure on a file that is now gone means the worker exited between
    # the existence check and the read: treat it as missing, not as invalid.
    if [[ "$holder_rc" -eq 2 && ! -e "$holder_path" && ! -L "$holder_path" ]]; then
      holder_rc=1
    fi
    [[ "$holder_rc" -ne 2 ]] || die 1 "live inbox holder is unavailable"
    # The worker clears its holder PID on exit, and the supervisor records the
    # exit status only after finalizing. A close landing in that window waits
    # for the receipt rather than reporting a missing or vanished holder.
    holder_signaled=0
    if [[ "$holder_rc" -eq 0 ]]; then
      holder_identity=0
      recorded_pid_identity "$holder_path" "$RECORDED_PID" || holder_identity=$?
      case "$holder_identity" in
        0)
          if kill -USR1 "$RECORDED_PID" 2>/dev/null; then
            holder_signaled=1
          elif kill -0 "$RECORDED_PID" 2>/dev/null; then
            die 1 "could not signal live inbox holder"
          fi ;;
        2) die 1 "$(ps_unusable_message "$RECORDED_PID" close "$2")" ;;
        3) die 1 "live inbox holder is unavailable" ;;
        4)
          older_state=0
          older_pid_state "$RECORDED_PID" || older_state=$?
          [[ "$older_state" -ne 2 ]] || die 1 "$(ps_unusable_message "$RECORDED_PID" close "$2")"
          [[ "$older_state" -ne 0 ]] || die 1 "$(older_job_message "$2" "$RECORDED_PID" -USR1)" ;;
        5) holder_rc=1 ;;
      esac
    fi
    # The process in $JOB_DIR/pid writes the exit receipt, so once it is dead no
    # receipt is coming. Look for the receipt only after seeing it dead: it may
    # have written one just before it exited.
    if [[ "$holder_signaled" -eq 0 ]] && read_job_pid "$JOB_DIR/pid"; then
      writer_state=0
      recorded_pid_state "$JOB_DIR/pid" "$RECORDED_PID" || writer_state=$?
      [[ "$writer_state" -ne 2 ]] || die 1 "$(ps_unusable_message "$RECORDED_PID" close "$2")"
      if [[ "$writer_state" -ne 0 && ! -e "$JOB_DIR/exit" && ! -L "$JOB_DIR/exit" ]]; then
        [[ "$holder_rc" -ne 0 ]] || die 1 "live inbox holder is gone"
        die 1 "live inbox holder is unavailable"
      fi
    fi
    # Include the supervisor's final 1s process-group cleanup after live close.
    # SECONDS ticks on wall-clock seconds, so SECONDS + 11 could give up after
    # barely 10s, and counting sleep 0.1 polls overshoots by a fork per poll.
    # One Perl process waits on the monotonic clock for exactly 11s, so a system
    # clock adjustment (NTP step, manual change, wake from sleep) cannot end the
    # wait early or stretch it, the same clock call-timeout.pl and job-timeout.pl use.
    # A close that lands before the worker has written its holder PID keeps
    # polling for it inside the same deadline and signals it once it appears
    # (same checks as read_job_pid); it prints "signaled" when it does. A PID
    # file that appears with invalid contents fails at once (exit 2), like one
    # present from the start. The deadline is checked before every poll and
    # the last sleep stops at it, so nothing is signalled after it.
    # The start time gets the same checks as recorded_pid_identity: a live PID
    # with no start file exits 3, and one that cannot be confirmed exits 4 with the reason.
    # Only a missing PID file is polled, and a PID is probed once. A PID recorded
    # for a dead process stays dead for this job: the worker refuses to start
    # over an existing PID file, so probing it again could only signal an
    # unrelated process that reused the PID.
    late_signal=""
    [[ "$holder_rc" -ne 1 ]] || late_signal=1
    wait_rc=0
    wait_out="$(perl -MTime::HiRes=clock_gettime,CLOCK_MONOTONIC,sleep -e "$START_TIME_PERL"'
      my ($exit, $limit, $holder, $poll_holder, $ps_limit, $proc) = @ARGV;
      sub now { clock_gettime(CLOCK_MONOTONIC) }
      my $start_path = "$holder.start";
      my $end = now() + $limit;
      sub proc_text { # The caller reads whole files ($/ is undef).
        open(my $fh, "<", "$proc/$_[0]") or return undef;
        return scalar <$fh>;
      }
      sub start_of {
        my ($pid) = @_;
        local $/;
        local $ENV{TZ} = "UTC";
        local $ENV{LC_ALL} = "C";
        # A hung ps must not carry this wait far past its deadline.
        my $left = int($end - now() + 1);
        my $cap = $left > $ps_limit ? $ps_limit : $left < 2 ? 2 : $left;
        my $child = open(my $ps, "-|");
        return undef unless defined $child;
        unless ($child) {
          open(STDERR, ">", "/dev/null");
          $SIG{ALRM} = "DEFAULT";
          alarm $cap;
          exec { "ps" } "ps", "-o", "lstart=", "-p", $pid;
          exit 126;
        }
        my $value = <$ps>;
        close($ps) or return undef;
        return undef unless defined $value;
        $value =~ s/\A\s+|\s+\z//g;
        return undef unless length($value);
        # The same record as print_start_record writes.
        my ($boot, $stat) = (proc_text("sys/kernel/random/boot_id"), proc_text("$pid/stat"));
        return $value unless defined $boot && $boot =~ /\A([0-9a-f-]{36})\n?\z/;
        $boot = $1;
        return $value unless defined $stat && $stat =~ /.*\)(.*)/s;
        my $ticks = (split " ", $1)[19];
        return defined $ticks && $ticks =~ /\A[0-9]+\z/ ? "$value linux:$boot:$ticks" : $value;
      }
      $| = 1;
      until (-e $exit || -l $exit) {
        my $left = $end - now();
        exit 1 if $left <= 0;
        HOLDER: {
          last HOLDER unless $poll_holder && (-e $holder || -l $holder);
          if (-l $holder || !-f _ || (-s _) > 11) {
            last HOLDER unless -e $holder || -l $holder;
            exit 2;
          }
          if (open(my $fh, "<", $holder)) {
            local $/;
            my $value = <$fh>;
            close $fh;
            # The worker may remove the PID while we check or read it.
            last HOLDER unless -e $holder || -l $holder;
            exit 2 unless defined $value && $value =~ /\A([1-9][0-9]{0,9})\n?\z/;
            my $pid = $1;
            unless (-e $start_path || -l $start_path) {
              last HOLDER unless -e $holder || -l $holder;
              if (kill(0, $pid)) { print "older $pid\n"; exit 3; }
              my $gone = $!{ESRCH};
              # A sandbox can refuse the probe too; it blocks ps there as well.
              unless ($gone || defined start_of($$)) { print "blocked $pid\n"; exit 4; }
              $poll_holder = 0;
              last HOLDER;
            }
            exit 2 if -l $start_path || !-f _ || (-s _) > 129;
            open(my $sf, "<", $start_path) or do {
              last HOLDER unless -e $holder || -l $holder;
              exit 2;
            };
            my $recorded = <$sf>;
            close $sf;
            exit 2 unless defined $recorded && $recorded =~ /\A([ -~]{1,128})\n?\z/;
            $recorded = $1;
            my $live = start_of($pid);
            my $same = defined $live ? start_verdict($recorded, $live) : undef;
            if (!defined $same) {
              # ps failing says nothing about the process. Only ESRCH shows that it is gone.
              unless (!kill(0, $pid) && $!{ESRCH}) {
                print !defined $live ? "blocked" : $recorded =~ / linux:/ ? "ticks" : "second", " $pid\n";
                exit 4;
              }
            } elsif ($same) {
              exit 1 if now() >= $end;
              if (kill("USR1", $pid)) { print "signaled\n"; }
            }
            $poll_holder = 0;
          }
        }
        $left = $end - now();
        exit 1 if $left <= 0;
        sleep($left < 0.1 ? $left : 0.1);
      }
    ' "$JOB_DIR/exit" 11 "$holder_path" "$late_signal" "$PS_QUERY_LIMIT" "$PROC_ROOT")" || wait_rc=$?
    late_signaled=0
    if [[ "$wait_out" == *signaled* ]]; then
      holder_signaled=1
      late_signaled=1
    fi
    [[ "$wait_rc" -ne 2 ]] || die 1 "live inbox holder is unavailable"
    [[ "$wait_rc" -ne 3 ]] || die 1 "$(older_job_message "$2" "${wait_out##* }" -USR1)"
    if [[ "$wait_rc" -eq 4 ]]; then
      PID_DOUBT="${wait_out%% *}"
      die 1 "$(ps_unusable_message "${wait_out##* }" close "$2")"
    fi
    if [[ "$wait_rc" -ne 0 ]]; then
      [[ "$holder_signaled" -eq 1 ]] || {
        if [[ "$holder_rc" -eq 0 ]]; then die 1 "live inbox holder is gone"; fi
        die 1 "live inbox holder is unavailable"
      }
      # A late signal leaves the worker less than its budget. The 11s limit is
      # documented, so it is not restarted; the status stays 124.
      if [[ "$late_signaled" -eq 1 ]]; then
        die 124 "close signal sent late (the holder PID appeared after close started); the worker is still shutting down, run jobs close again for its exit status"
      fi
      die 124 "close signal sent, but the live worker did not terminate within 11s"
    fi
    read_exit_code "$JOB_DIR/exit" || die 1 "invalid recorded exit status"
    if [[ "$holder_signaled" -eq 0 ]]; then
      echo "already closed (exit $RECORDED_EXIT)"
      exit "$RECORDED_EXIT"
    fi
    events_path="$JOB_DIR/events.jsonl"
    result_count="$(live_count_result_events "$JOB_VENDOR" "$events_path")"
    echo "closed $2 (result_events=$result_count exit=$RECORDED_EXIT)"
    exit "$RECORDED_EXIT"
    ;;
  tail)
    # Peek at the live public output stream of one job (running or done)
    # without touching its exit contract. Only out.txt is shown; stderr and
    # worker logs stay private to `result` and the job directory.
    [[ "$JSON_MODE" -eq 0 && $# -ge 2 ]] || usage
    tail_id="$2"
    lines=20
    shift 2
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --lines)
          [[ $# -ge 2 ]] || usage
          lines="$2"; shift 2 ;;
        *) usage ;;
      esac
    done
    [[ "$lines" =~ ^([1-9][0-9]{0,2}|1000)$ ]] || {
      die 2 "invalid --lines value (want 1..1000)"
    }
    select_job "$tail_id"
    out_path="$JOB_DIR/out.txt"
    if [[ -L "$out_path" ]]; then
      die 1 "unsafe output path (symlink)"
    fi
    if [[ ! -f "$out_path" ]]; then
      die 1 "no output yet"
    fi
    tail -n "$lines" -- "$out_path" ;;
  retry|resume)
    # Re-dispatch a COMPLETED job with its recorded route and original task
    # text. Metadata parsing is fail-closed: any value that needed JSON
    # escaping does not match the strict patterns below and refuses to retry,
    # so corrupted or hand-edited metadata can never smuggle flags or paths.
    [[ "$JSON_MODE" -eq 0 && $# -ge 2 ]] || usage
    retry_action="$1"
    retry_id="$2"
    retry_background=0
    shift 2
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --background) retry_background=1; shift ;;
        --caller-context)
          [[ "$#" -ge 2 ]] || die 2 "retry --caller-context requires a file"
          export OMNILANE_AA_CALLER_CONTEXT="$2"
          unset OMNILANE_AA_OPERATOR_ASSERTED_HUMAN
          shift 2 ;;
        --operator-asserted-human)
          export OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1
          unset OMNILANE_AA_CALLER_CONTEXT
          shift ;;
        *) usage ;;
      esac
    done
    select_job "$retry_id"
    read_exit_code "$JOB_DIR/exit" || {
      die 1 "retry needs a completed job (still running, or invalid exit metadata)"
    }
    read_public_metadata "$JOB_DIR/meta.json" || {
      die 1 "cannot retry: unreadable job metadata"
    }
    retry_metadata_flag="--metadata"
    resume_id=""
    if [[ "$retry_action" == "resume" ]]; then
      resume_id="$(python3 "$OMNILANE_REPO/scripts/lib/codex_resume.py" manual-session "$JOB_DIR")" || exit $?
      retry_metadata_flag="--resume-metadata"
      # Use the same verified caller discovery as dispatch; never assert human
      # authority on behalf of the operator or borrow the old caller's identity.
      if [[ -z "${OMNILANE_AA_CALLER_CONTEXT:-}" && "${OMNILANE_AA_OPERATOR_ASSERTED_HUMAN:-0}" != "1" &&
            "${OMNILANE_AA_CALLER_FROM_PROCESS:-1}" != "0" ]]; then
        OMNILANE_AA_CALLER_CONTEXT="$(python3 "$OMNILANE_REPO/scripts/lib/caller_identity.py" --registry "$JOB_DIR/aa-registry.json")" || exit $?
        export OMNILANE_AA_CALLER_CONTEXT
      fi
    fi
    retry_fields_text="$(python3 "$OMNILANE_REPO/scripts/lib/aa_retry.py" "$retry_metadata_flag" "$JOB_DIR")" || exit $?
    retry_fields=()
    while IFS= read -r retry_field; do retry_fields+=("$retry_field"); done <<< "$retry_fields_text"
    [[ "${#retry_fields[@]}" -eq 8 ]] || die 1 "invalid retry metadata fields"
    retry_lane="${retry_fields[0]}"; retry_vendor="${retry_fields[1]}"
    retry_model="${retry_fields[2]}"; retry_effort="${retry_fields[3]}"
    retry_timeout="${retry_fields[4]}"; retry_job_timeout="${retry_fields[5]}"
    retry_mode="${retry_fields[6]}"; retry_workdir="${retry_fields[7]}"
    task_path="$JOB_DIR/task.txt"
    [[ -f "$task_path" && ! -L "$task_path" ]] || {
      die 1 "cannot retry: original task text is missing"
    }
    [[ -d "$retry_workdir" ]] || {
      die 1 "cannot retry: original workdir no longer exists: $retry_workdir"
    }
    retry_args=(--mode "$retry_mode" --workdir "$retry_workdir" --timeout "$retry_timeout")
    policy_retry_args="$(python3 "$OMNILANE_REPO/scripts/lib/aa_retry.py" "$JOB_DIR")" || exit $?
    while IFS= read -r policy_arg; do
      retry_args+=("$policy_arg")
    done <<< "$policy_retry_args"
    # Retry reauthorizes under the original job, not the current shell identity.
    unset OMNILANE_AA_CALLER_CONTEXT OMNILANE_AA_OPERATOR_ASSERTED_HUMAN OMNILANE_AA_TRANSPORT_OVERLAY OMNILANE_AA_OVERLAY_SHA256

    [[ "$retry_job_timeout" == "null" ]] || retry_args+=(--job-timeout "$retry_job_timeout")
    # dispatch --vendor only accepts real CLI vendors; an exec gate is re-run
    # through normal lane resolution plus the recorded --model script path.
    [[ "$retry_vendor" == "exec" ]] || retry_args+=(--vendor "$retry_vendor")
    [[ -z "$retry_model" ]] || retry_args+=(--model "$retry_model")
    [[ -z "$retry_effort" ]] || retry_args+=(--effort "$retry_effort")
    [[ "$retry_background" -eq 0 ]] || retry_args+=(--background)
    if [[ "$retry_action" == "resume" ]]; then
      # Reuse the existing runner's explicit session surface. A new dispatch
      # rechecks authority and locks; it never resubmits the original task.
      export OMNILANE_THREAD_MODE=resume OMNILANE_THREAD_ID="$resume_id"
      unset OMNILANE_THREAD_NAME
      retry_args+=(--executor cli --no-resume)
      [[ "$retry_background" -eq 0 ]] || retry_args+=(--single-shot)
      exec bash "$OMNILANE_REPO/scripts/dispatch.sh" "${retry_args[@]}" \
        "$retry_lane" - < <(python3 "$OMNILANE_REPO/scripts/lib/codex_resume.py" continue-prompt)
    fi
    exec bash "$OMNILANE_REPO/scripts/dispatch.sh" "${retry_args[@]}" \
      "$retry_lane" - < "$task_path" ;;
  audit)
    limit=100
    shift
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --last)
          [[ $# -ge 2 ]] || usage
          limit="$2"; shift 2 ;;
        *) usage ;;
      esac
    done
    [[ "$limit" =~ ^[1-9][0-9]{0,3}$ && "$limit" -le 10000 ]] || {
      die 2 "invalid --last value (want 1..10000)"
    }

    findings=0
    sampled=0
    passed=0
    failed=0
    ids=()
    audit_scopes=()
    audit_codes=()
    passed_ids=()
    audit_emit() {
      audit_scopes+=("$1")
      audit_codes+=("$2")
      [[ "$JSON_MODE" -eq 1 ]] || printf 'FAIL %s %s\n' "$1" "$2"
    }
    if [[ -d "$JOBS" ]]; then
      mode="$(path_mode "$JOBS" 2>/dev/null || true)"
      if [[ "$mode" != "700" ]]; then
        audit_emit store unsafe-store-mode
        findings=$((findings + 1))
      fi
      for job_dir in "$JOBS"/*; do
        [[ -e "$job_dir" || -L "$job_dir" ]] || continue
        if [[ -L "$job_dir" || ! -d "$job_dir" ]]; then
          audit_emit store unsafe-job-entry
          findings=$((findings + 1))
          continue
        fi
        id="${job_dir##*/}"
        if [[ ! "$id" =~ $JOB_ID_PATTERN ]]; then
          audit_emit store invalid-job-name
          findings=$((findings + 1))
          continue
        fi
        ids+=("$id")
      done
    fi

    if [[ ${#ids[@]} -gt 0 ]]; then
      while IFS= read -r id; do
        sampled=$((sampled + 1))
        job_failed=0
        job_dir="$JOBS/$id"
        if [[ ! -d "$job_dir" || -L "$job_dir" ]]; then
          audit_emit "$id" changed-job-path
          findings=$((findings + 1)); failed=$((failed + 1))
          continue
        fi
        mode="$(path_mode "$job_dir" 2>/dev/null || true)"
        if [[ "$mode" != "700" ]]; then
          audit_emit "$id" unsafe-job-mode
          findings=$((findings + 1)); job_failed=1
        fi
        for artifact in "$job_dir"/*; do
          [[ -e "$artifact" || -L "$artifact" ]] || continue
      if [[ -L "$artifact" ]]; then
        audit_emit "$id" symlink-artifact
        findings=$((findings + 1)); job_failed=1
      elif [[ -d "$artifact" ]]; then
        audit_emit "$id" nested-directory
        findings=$((findings + 1)); job_failed=1
        elif [[ -p "$artifact" && ( "${artifact##*/}" == "inbox.fifo" ||
                                    "${artifact##*/}" == "runner-inbox.fifo" ) ]]; then
        mode="$(path_mode "$artifact" 2>/dev/null || true)"
        if [[ "$mode" != "600" ]]; then
          audit_emit "$id" unsafe-fifo-mode
          findings=$((findings + 1)); job_failed=1
        fi
      elif [[ -f "$artifact" ]]; then
            mode="$(path_mode "$artifact" 2>/dev/null || true)"
            # dispatch stores the worker copy read-only so a running job cannot be rewritten.
            if [[ "$mode" != "600" &&
                  ! ( "${artifact##*/}" == "job-worker.sh" && "$mode" == "400" ) ]]; then
              audit_emit "$id" unsafe-file-mode
              findings=$((findings + 1)); job_failed=1
            fi
          else
            audit_emit "$id" unsafe-artifact-type
            findings=$((findings + 1)); job_failed=1
          fi
        done
        if [[ ! -f "$job_dir/task.txt" || -L "$job_dir/task.txt" ]]; then
          audit_emit "$id" missing-task
          findings=$((findings + 1)); job_failed=1
        fi
        AUDIT_METADATA_NATIVE=0
        if ! read_public_metadata "$job_dir/meta.json" ||
           ! parse_audit_metadata "$PUBLIC_METADATA"; then
          audit_emit "$id" invalid-metadata
          findings=$((findings + 1)); job_failed=1
        fi
        if [[ -e "$job_dir/pid" || -L "$job_dir/pid" ]]; then
          if ! read_job_pid "$job_dir/pid"; then
            audit_emit "$id" invalid-pid
            findings=$((findings + 1)); job_failed=1
          fi
        elif [[ "$AUDIT_METADATA_NATIVE" -ne 1 ]]; then
          # The caller's own sub-agent runs a native handoff; omnilane starts no process for it.
          audit_emit "$id" missing-pid
          findings=$((findings + 1)); job_failed=1
        fi
        if [[ -e "$job_dir/exit" || -L "$job_dir/exit" ]]; then
          if ! read_exit_code "$job_dir/exit"; then
            audit_emit "$id" invalid-exit
            findings=$((findings + 1)); job_failed=1
          fi
        fi
        if [[ "$job_failed" -eq 0 ]]; then
          passed_ids+=("$id")
          [[ "$JSON_MODE" -eq 1 ]] || printf 'PASS %s\n' "$id"
          passed=$((passed + 1))
        else
          failed=$((failed + 1))
        fi
      done < <(printf '%s\n' "${ids[@]}" | LC_ALL=C sort -r | sed -n "1,${limit}p")
    fi
    if [[ "$JSON_MODE" -eq 1 ]]; then
      printf '{"schema_version":1,"command":"audit","sampled":%s,"passed":%s,"failed":%s,"findings":[' \
        "$sampled" "$passed" "$failed"
      for ((index = 0; index < ${#audit_codes[@]}; index++)); do
        [[ "$index" -eq 0 ]] || printf ','
        printf '{"scope":"%s","code":"%s"}' \
          "$(json_escape "${audit_scopes[$index]}")" "$(json_escape "${audit_codes[$index]}")"
      done
      printf '],"passed_ids":['
      for ((index = 0; index < ${#passed_ids[@]}; index++)); do
        [[ "$index" -eq 0 ]] || printf ','
        printf '"%s"' "$(json_escape "${passed_ids[$index]}")"
      done
      printf ']}\n'
    else
      printf 'audit: sampled=%s passed=%s failed=%s findings=%s\n' \
        "$sampled" "$passed" "$failed" "$findings"
    fi
    [[ "$findings" -eq 0 ]] || exit 1 ;;
  recommend)
    limit=100
    minimum_samples=3
    filter_lane=""
    shift
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --last)
          [[ $# -ge 2 ]] || usage
          limit="$2"; shift 2 ;;
        --lane)
          [[ $# -ge 2 ]] || usage
          filter_lane="$2"; shift 2 ;;
        --min-samples)
          [[ $# -ge 2 ]] || usage
          minimum_samples="$2"; shift 2 ;;
        *) usage ;;
      esac
    done
    [[ "$limit" =~ ^[1-9][0-9]{0,3}$ && "$limit" -le 10000 ]] || {
      die 2 "invalid --last value (want 1..10000)"
    }
    [[ "$minimum_samples" =~ ^[1-9][0-9]{0,2}$ && "$minimum_samples" -le 1000 ]] || {
      die 2 "invalid --min-samples value (want 1..1000)"
    }
    [[ -z "$filter_lane" || "$filter_lane" =~ ^[a-z][a-z0-9-]*$ ]] || die 2 "invalid --lane value"
    sampled=0
    completed=0
    running=0
    pending=0
    dead=0
    expired=0
    invalid_exit=0
    invalid_metadata=0
    ids=()
    outcomes=()
    if [[ -d "$JOBS" ]]; then
      for job_dir in "$JOBS"/*; do
        [[ -d "$job_dir" && ! -L "$job_dir" ]] || continue
        id="${job_dir##*/}"
        [[ "$id" =~ $JOB_ID_PATTERN ]] || continue
        ids+=("$id")
      done
    fi
    if [[ ${#ids[@]} -gt 0 ]]; then
      while IFS= read -r id; do
        job_dir="$JOBS/$id"
        metadata_path="$job_dir/meta.json"
        meta_ok=0
        if read_public_metadata "$metadata_path" &&
           parse_stats_metadata "$PUBLIC_METADATA"; then
          meta_ok=1
        fi
        if [[ -n "$filter_lane" ]]; then
          [[ "$meta_ok" -eq 1 && "$filter_lane" == "$STATS_LANE" ]] || continue
        fi
        sampled=$((sampled + 1))
        if [[ "$meta_ok" -ne 1 ]]; then
          invalid_metadata=$((invalid_metadata + 1))
          continue
        fi
        read_job_state "$job_dir"
        case "$JOB_STATE" in
          running) running=$((running + 1)); continue ;;
          pending) pending=$((pending + 1)); continue ;;
          dead) dead=$((dead + 1)); continue ;;
          expired) expired=$((expired + 1)); continue ;;
          invalid) invalid_exit=$((invalid_exit + 1)); continue ;;
          unknown) continue ;;
          removed) sampled=$((sampled - 1)); continue ;;
        esac
        completed=$((completed + 1))
        outcomes+=("$STATS_LANE"$'\t'"$STATS_VENDOR"$'\t'"$JOB_STATE_EXIT")
      done < <(printf '%s\n' "${ids[@]}" | LC_ALL=C sort -r | sed -n "1,${limit}p")
    fi
    rows="$(build_recommendation_rows "$minimum_samples" ${outcomes[@]+"${outcomes[@]}"})"
    if [[ "$JSON_MODE" -eq 1 ]]; then
      recommendations="$(recommendations_json "$rows")"
      printf '{"schema_version":1,"command":"recommend","ok":true,"sampled":%s,"completed":%s,"excluded":{"running":%s,"invalid_exit":%s,"invalid_metadata":%s,"pending":%s,"dead":%s,"expired":%s},"minimum_samples":%s,"recommendations":%s}\n' \
        "$sampled" "$completed" "$running" "$invalid_exit" "$invalid_metadata" \
        "$pending" "$dead" "$expired" "$minimum_samples" "$recommendations"
    else
      printf 'recommendations: sampled=%s completed=%s running=%s invalid_exit=%s invalid_metadata=%s min_samples=%s pending=%s dead=%s expired=%s\n' \
        "$sampled" "$completed" "$running" "$invalid_exit" "$invalid_metadata" "$minimum_samples" "$pending" "$dead" "$expired"
      print_recommendations "$rows" "$minimum_samples"
    fi ;;
  stats)
    limit=100
    filter_lane=""; filter_vendor=""
    shift
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --last)
          [[ $# -ge 2 ]] || usage
          limit="$2"; shift 2 ;;
        --lane)
          [[ $# -ge 2 ]] || usage
          filter_lane="$2"; shift 2 ;;
        --vendor)
          [[ $# -ge 2 ]] || usage
          filter_vendor="$2"; shift 2 ;;
        *) usage ;;
      esac
    done
    [[ "$limit" =~ ^[1-9][0-9]{0,3}$ && "$limit" -le 10000 ]] || {
      die 2 "invalid --last value (want 1..10000)"
    }
    [[ -z "$filter_lane" || "$filter_lane" =~ ^[a-z][a-z0-9-]*$ ]] || die 2 "invalid --lane value"
    [[ -z "$filter_vendor" ]] || omnilane_known_vendor "$filter_vendor" || die 2 "invalid --vendor value"
    sampled=0
    succeeded=0
    failed=0
    call_timed_out=0
    running=0
    pending=0
    dead=0
    expired=0
    invalid_exit=0
    invalid_metadata=0
    ids=()
    lanes=()
    vendors=()
    if [[ -d "$JOBS" ]]; then
      for job_dir in "$JOBS"/*; do
        [[ -d "$job_dir" && ! -L "$job_dir" ]] || continue
        id="${job_dir##*/}"
        [[ "$id" =~ $JOB_ID_PATTERN ]] || continue
        ids+=("$id")
      done
    fi
    if [[ ${#ids[@]} -gt 0 ]]; then
      while IFS= read -r id; do
        job_dir="$JOBS/$id"
        # Resolve lane/vendor first so a --lane/--vendor filter can exclude a job
        # before it counts toward any aggregate.
        meta_ok=0
        metadata_path="$job_dir/meta.json"
        if read_public_metadata "$metadata_path" &&
           parse_stats_metadata "$PUBLIC_METADATA"; then
          meta_ok=1
        fi
        if [[ -n "$filter_lane" || -n "$filter_vendor" ]]; then
          [[ "$meta_ok" -eq 1 ]] || continue
          [[ -z "$filter_lane" || "$filter_lane" == "$STATS_LANE" ]] || continue
          [[ -z "$filter_vendor" || "$filter_vendor" == "$STATS_VENDOR" ]] || continue
        fi
        sampled=$((sampled + 1))
        read_job_state "$job_dir"
        case "$JOB_STATE" in
          done|cancelled)
            if [[ "$JOB_STATE_EXIT" -eq 0 ]]; then
              succeeded=$((succeeded + 1))
            else
              failed=$((failed + 1))
              if [[ "$JOB_STATE_EXIT" -eq 142 ]]; then call_timed_out=$((call_timed_out + 1)); fi
            fi
            ;;
          running) running=$((running + 1)) ;;
          pending) pending=$((pending + 1)) ;;
          dead) dead=$((dead + 1)) ;;
          expired) expired=$((expired + 1)) ;;
          invalid) invalid_exit=$((invalid_exit + 1)) ;;
          removed) sampled=$((sampled - 1)); continue ;;
        esac
        if [[ "$meta_ok" -eq 1 ]]; then
          lanes+=("$STATS_LANE")
          vendors+=("$STATS_VENDOR")
        else
          invalid_metadata=$((invalid_metadata + 1))
        fi
      done < <(printf '%s\n' "${ids[@]}" | LC_ALL=C sort -r | sed -n "1,${limit}p")
    fi
    completed=$((succeeded + failed))
    success_rate=0
    [[ "$completed" -eq 0 ]] || success_rate=$((succeeded * 100 / completed))
    valid_metadata=$((sampled - invalid_metadata))
    if [[ "$JSON_MODE" -eq 1 ]]; then
      lanes_json='[]'
      vendors_json='[]'
      if [[ "$valid_metadata" -gt 0 ]]; then
        lanes_json="$(json_stat_counts "${lanes[@]}")"
        vendors_json="$(json_stat_counts "${vendors[@]}")"
      fi
      printf '{"schema_version":1,"command":"stats","ok":true,"sampled":%s,"succeeded":%s,"failed":%s,"running":%s,"invalid_exit":%s,"success_rate":%s,"invalid_metadata":%s,"lanes":%s,"vendors":%s,"pending":%s,"dead":%s,"expired":%s,"call_timed_out":%s}\n' \
        "$sampled" "$succeeded" "$failed" "$running" "$invalid_exit" "$success_rate" \
        "$invalid_metadata" "$lanes_json" "$vendors_json" "$pending" "$dead" "$expired" "$call_timed_out"
    else
      printf 'jobs: sampled=%s succeeded=%s failed=%s running=%s invalid_exit=%s success_rate=%s%% pending=%s dead=%s expired=%s call_timed_out=%s\n' \
        "$sampled" "$succeeded" "$failed" "$running" "$invalid_exit" "$success_rate" "$pending" "$dead" "$expired" "$call_timed_out"
      printf 'invalid_metadata=%s\n' "$invalid_metadata"
      if [[ "$valid_metadata" -gt 0 ]]; then
        print_stat_counts lane "${lanes[@]}"
        print_stat_counts vendor "${vendors[@]}"
      fi
    fi ;;
  list)
    filter_lane=""; filter_vendor=""; filter_status=""
    shift
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --lane)   [[ $# -ge 2 ]] || usage; filter_lane="$2"; shift 2 ;;
        --vendor) [[ $# -ge 2 ]] || usage; filter_vendor="$2"; shift 2 ;;
        --status) [[ $# -ge 2 ]] || usage; filter_status="$2"; shift 2 ;;
        *) usage ;;
      esac
    done
    [[ -z "$filter_lane" || "$filter_lane" =~ ^[a-z][a-z0-9-]*$ ]] || die 2 "invalid --lane value"
    [[ -z "$filter_vendor" ]] || omnilane_known_vendor "$filter_vendor" || die 2 "invalid --vendor value"
    case "$filter_status" in
      ""|running|done|dead|pending|cancelled|expired) ;;
      *) die 2 "invalid --status value (want running, done, dead, pending, cancelled or expired)" ;;
    esac
    if [[ ! -d "$JOBS" ]]; then
      [[ "$JSON_MODE" -eq 0 ]] || printf '{"schema_version":1,"command":"list","ok":true,"jobs":[]}\n'
      exit 0
    fi
    ids=()
    for job_dir in "$JOBS"/*; do
      [[ -d "$job_dir" && ! -L "$job_dir" ]] || continue
      id="${job_dir##*/}"
      [[ "$id" =~ $JOB_ID_PATTERN ]] || continue
      ids+=("$id")
    done
    if [[ ${#ids[@]} -eq 0 ]]; then
      [[ "$JSON_MODE" -eq 0 ]] || printf '{"schema_version":1,"command":"list","ok":true,"jobs":[]}\n'
      exit 0
    fi
    [[ "$JSON_MODE" -eq 0 ]] || printf '{"schema_version":1,"command":"list","ok":true,"jobs":['
    json_first=1
    shown=0
    while IFS= read -r id; do
      read_job_state "$JOBS/$id"
      [[ "$JOB_STATE" != "removed" ]] || continue
      json_state="$JOB_STATE"
      exit_json="$JOB_STATE_EXIT"
      if is_native_job "$JOBS/$id"; then
        state="$json_state"
      else
        case "$JOB_STATE" in
          done) state="done(exit $JOB_STATE_EXIT)" ;;
          invalid) state="done(invalid exit metadata)" ;;
          *) state="$JOB_STATE" ;;
        esac
      fi
      metadata=""
      metadata_json="null"
      metadata_status="missing"
      metadata_path="$JOBS/$id/meta.json"
      if [[ -f "$metadata_path" && ! -L "$metadata_path" ]]; then
        if read_public_metadata "$metadata_path"; then
          metadata="$PUBLIC_METADATA"
          if [[ "$JSON_MODE" -eq 0 ]] || valid_utf8 "$PUBLIC_METADATA"; then
            metadata_json="\"$(json_escape "$PUBLIC_METADATA")\""
            metadata_status="valid"
          else
            metadata_status="invalid"
          fi
        else
          metadata="[invalid metadata]"
          metadata_status="invalid"
        fi
      elif [[ -e "$metadata_path" || -L "$metadata_path" ]]; then
        metadata_status="invalid"
      fi
      if [[ -n "$filter_status" ]]; then
        case "$json_state" in
          done) [[ "$filter_status" == "done" ]] || continue ;;
          running|dead) [[ "$filter_status" == "$json_state" ]] || continue ;;
          # It may well be running: hiding it here would read as "not running".
          unknown) [[ "$filter_status" == "running" ]] || continue ;;
          pending|cancelled|expired) [[ "$filter_status" == "$json_state" ]] || continue ;;
          *) continue ;;
        esac
      fi
      if [[ -n "$filter_lane" || -n "$filter_vendor" ]]; then
        if [[ "$metadata_status" == "valid" ]] && parse_stats_metadata "$metadata"; then
          [[ -z "$filter_lane" || "$filter_lane" == "$STATS_LANE" ]] || continue
          [[ -z "$filter_vendor" || "$filter_vendor" == "$STATS_VENDOR" ]] || continue
        else
          continue
        fi
      fi
      if [[ "$JSON_MODE" -eq 1 ]]; then
        [[ "$json_first" -eq 1 ]] || printf ','
        json_first=0
        printf '{"id":"%s","state":"%s","exit_code":%s,"metadata":%s,"metadata_status":"%s"}' \
          "$(json_escape "$id")" "$json_state" "$exit_json" "$metadata_json" "$metadata_status"
      else
        printf '%s  %s  %s\n' "$id" "$state" "$metadata"
      fi
      shown=$((shown + 1))
      if [[ "$shown" -ge 20 ]]; then break; fi
    done < <(printf '%s\n' "${ids[@]}" | LC_ALL=C sort -r)
    [[ "$JSON_MODE" -eq 0 ]] || printf ']}\n' ;;
  status)
    [[ $# -eq 2 ]] || usage
    select_job "$2"
    [[ "$JSON_MODE" -eq 1 ]] || print_isolation_notice
    read_cli_job_state "$JOB_DIR"
    [[ "$JOB_STATE" != "invalid" && "$JOB_STATE" != "removed" ]] || die 1 "$JOB_STATE_REASON"
    recovery_json="$(python3 "$OMNILANE_REPO/scripts/lib/codex_resume.py" fields "$JOB_DIR" 2>/dev/null)" || recovery_json='{}'
    recovery_json="${recovery_json#\{}"; recovery_json="${recovery_json%\}}"
    [[ -z "$recovery_json" ]] || recovery_json=",$recovery_json"
    recovery_state="done"
    if [[ "$recovery_json" == *'"outcome":"interrupted-needs-decision"'* ]]; then
      recovery_state=interrupted
    elif [[ "$recovery_json" == *'"outcome":"completed-with-transport-error"'* ]]; then
      recovery_state="completed-with-transport-error"
    fi
    if [[ "$JOB_STATE" == "done" ]]; then
      # The supervisor records processes found by the job marker after the group stopped.
      leftovers_json="" leftovers_text=""
      if [[ -f "$JOB_DIR/leftovers" && ! -L "$JOB_DIR/leftovers" ]]; then
        leftovers_line="$(head -n 1 "$JOB_DIR/leftovers" 2>/dev/null || true)"
        if [[ "$leftovers_line" =~ ^reaped=([0-9]+|unknown)\ remaining=([0-9]+|unknown)$ ]]; then
          leftovers_reaped="${BASH_REMATCH[1]}" leftovers_remaining="${BASH_REMATCH[2]}"
          [[ "$leftovers_reaped" == unknown ]] && leftovers_reaped='"unknown"'
          [[ "$leftovers_remaining" == unknown ]] && leftovers_remaining='"unknown"'
          leftovers_json=",\"leftovers\":{\"reaped\":$leftovers_reaped,\"remaining\":$leftovers_remaining}"
          [[ "${BASH_REMATCH[2]}" == 0 ]] || leftovers_text=" leftovers=${BASH_REMATCH[2]}"
        fi
      fi
      if [[ "$JSON_MODE" -eq 1 ]]; then
        printf '{"schema_version":1,"command":"status","ok":true,"job":{"id":"%s","state":"%s","exit_code":%s%s}}\n' \
          "$(json_escape "$2")" "$recovery_state" "$JOB_STATE_EXIT" "$leftovers_json$recovery_json"
      else
        echo "$recovery_state exit=$JOB_STATE_EXIT$leftovers_text"
      fi
    else
      if [[ "$JSON_MODE" -eq 1 ]]; then
        if [[ -n "$JOB_STATE_REASON" ]]; then
          printf '{"schema_version":1,"command":"status","ok":true,"job":{"id":"%s","state":"%s","exit_code":null,"reason":"%s"%s}}\n' \
            "$(json_escape "$2")" "$JOB_STATE" "$(json_escape "$JOB_STATE_REASON")" "$recovery_json"
        else
          printf '{"schema_version":1,"command":"status","ok":true,"job":{"id":"%s","state":"running","exit_code":null%s}}\n' \
            "$(json_escape "$2")" "$recovery_json"
        fi
      elif [[ -n "$JOB_STATE_REASON" ]]; then
        printf '%s (%s)\n' "$JOB_STATE" "$JOB_STATE_REASON"
      else
        echo "running"
      fi
    fi
    if [[ "$JSON_MODE" -eq 0 ]]; then
      if [[ "$JOB_STATE" == "done" ]]; then
        python3 "$OMNILANE_REPO/scripts/lib/codex_resume.py" human "$JOB_DIR" 2>/dev/null || true
      fi
      print_mode_notice
    fi ;;
  wait)
    [[ "$JSON_MODE" -eq 0 && $# -ge 2 ]] || usage
    wait_id="$2"
    wait_timeout=600
    shift 2
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --timeout)
          [[ $# -ge 2 ]] || usage
          wait_timeout="$2"; shift 2 ;;
        *) usage ;;
      esac
    done
    [[ "$wait_timeout" =~ ^(0|[1-9][0-9]{0,4})$ && "$wait_timeout" -le 86400 ]] || {
      die 2 "invalid --timeout value (want 0..86400)"
    }
    select_job "$wait_id"
    # A killed waiter used to exit silently, which a caller reading only its
    # output took for "wait ended while the job still runs". Say what stopped.
    wait_interrupted() {
      printf 'wait interrupted by %s before job %s finished; only the wait stopped, the job was not cancelled (check: omnilane jobs status %s)\n' \
        "$1" "$wait_id" "$wait_id" >&2
      exit "$2"
    }
    trap 'wait_interrupted SIGTERM 143' TERM
    trap 'wait_interrupted SIGHUP 129' HUP
    trap 'wait_interrupted SIGINT 130' INT
    wait_started="$SECONDS"
    while true; do
      [[ -d "$JOB_DIR" && ! -L "$JOB_DIR" ]] || {
        die 1 "job disappeared while waiting"
      }
      if is_native_job "$JOB_DIR"; then
        read_job_state "$JOB_DIR"
        case "$JOB_STATE" in
          expired) printf 'expired (%s)\n' "$JOB_STATE_REASON"; exit 125 ;;
          done|cancelled) echo "done exit=$JOB_STATE_EXIT"; exit "$JOB_STATE_EXIT" ;;
        esac
        if [[ $((SECONDS - wait_started)) -ge "$wait_timeout" ]]; then
          printf 'wait timeout after %ss\n' "$wait_timeout" >&2
          exit 124
        fi
        sleep 1
        continue
      fi
      exit_path="$JOB_DIR/exit"
      if [[ -e "$exit_path" || -L "$exit_path" ]]; then
        read_exit_code "$exit_path" || {
          die 1 "invalid recorded exit status"
        }
        echo "done exit=$RECORDED_EXIT"
        exit "$RECORDED_EXIT"
      fi

      pid=""; pid_state="missing"
      if [[ -e "$JOB_DIR/pid" || -L "$JOB_DIR/pid" ]]; then
        if read_job_pid "$JOB_DIR/pid"; then
          pid="$RECORDED_PID"; pid_state="valid"
        else
          pid_state="invalid"
        fi
      fi
      if [[ "$pid_state" == "invalid" ]]; then
        # A pid file that vanished between the existence check and the bounded
        # read is a job being removed, not corrupt metadata; loop again so the
        # directory check reports the disappearance.
        if [[ ! -e "$JOB_DIR/pid" && ! -L "$JOB_DIR/pid" ]]; then
          continue
        fi
        echo "dead (invalid pid metadata)"
        exit 125
      elif [[ "$pid_state" == "valid" ]]; then
        wait_pid_state=0
        recorded_pid_state "$JOB_DIR/pid" "$pid" || wait_pid_state=$?
        [[ "$wait_pid_state" -ne 2 ]] || die 1 "$(ps_unusable_message "$pid" wait "${JOB_DIR##*/}")"
        if [[ "$wait_pid_state" -ne 0 ]]; then
          if [[ -e "$exit_path" || -L "$exit_path" ]]; then
            continue
          fi
          # The pid file read above can vanish before the identity check while
          # the job is being removed, and recorded_pid_state then reports the
          # worker as gone. Loop again instead: the directory check reports a
          # removed job, and a job without a pid file is polled as before.
          if [[ ! -e "$JOB_DIR/pid" && ! -L "$JOB_DIR/pid" ]]; then
            continue
          fi
          [[ "$wait_pid_state" -ne 3 ]] || die 1 "$(invalid_start_message "${JOB_DIR##*/}" "$JOB_DIR" "$pid" "wait stopped without an answer")"
          note_pid_mismatch "$JOB_DIR/pid" "$pid"
          echo "dead (worker gone, no exit recorded)"
          exit 125
        fi
      fi

      wait_elapsed=$((SECONDS - wait_started))
      if [[ "$wait_elapsed" -ge "$wait_timeout" ]]; then
        printf 'wait timeout after %ss\n' "$wait_timeout" >&2
        exit 124
      fi
      sleep 1
    done ;;
  cancel)
    [[ $# -eq 2 ]] || usage
    select_job "$2"
    CANCEL_JOB_ID="$2"
    exit_path="$JOB_DIR/exit"
    if [[ -e "$exit_path" || -L "$exit_path" ]]; then
      if read_exit_code "$exit_path"; then
        cancel_report already_finished "$RECORDED_EXIT" "already finished (exit $RECORDED_EXIT)"
      else
        cancel_report already_finished null "already finished (invalid exit metadata)"
      fi
    fi
    pid=""; pid_state="missing"
    if [[ -e "$JOB_DIR/pid" || -L "$JOB_DIR/pid" ]]; then
      if read_job_pid "$JOB_DIR/pid"; then pid="$RECORDED_PID"; pid_state="valid"; else pid_state="invalid"; fi
    fi
    if [[ "$pid_state" != "valid" ]]; then
      cancel_report not_running null "not running (no live worker to cancel)"
    fi
    cancel_identity=0
    recorded_pid_identity "$JOB_DIR/pid" "$pid" || cancel_identity=$?
    case "$cancel_identity" in
      0) ;;
      2) cancel_refuse "$([[ -n "$PID_DOUBT" ]] && echo start-time-unclear || echo ps-unavailable)" "$pid" "$(ps_unusable_message "$pid" cancel "$2")" ;;
      3) cancel_refuse invalid-start-time "$pid" "$(invalid_start_message "$2" "$JOB_DIR" "$pid" "no signal was sent")" ;;
      4)
        older_state=0
        older_pid_state "$pid" || older_state=$?
        [[ "$older_state" -ne 2 ]] || cancel_refuse ps-unavailable "$pid" "$(ps_unusable_message "$pid" cancel "$2")"
        [[ "$older_state" -ne 0 ]] || cancel_refuse older-job "$pid" "$(older_job_message "$2" "$pid" -TERM)"
        cancel_report not_running null "not running (no live worker to cancel)" ;;
      *)
        note_pid_mismatch "$JOB_DIR/pid" "$pid"
        cancel_report not_running null "not running (no live worker to cancel)" ;;
    esac
    # Supervised workers lead a process group of their own (background `set -m`),
    # and that leader traps SIGTERM to record a best-effort exit code. Signalling
    # the whole group lets the supervisor stop the worker's session as well. The
    # group is checked again before SIGKILL; a check narrows, but cannot close, the
    # window between the ps snapshot and the signal.
    if ! cancel_group_check "$pid"; then
      if [[ "$CANCEL_REFUSAL_CODE" == worker-unlisted ]]; then
        # Gone between the identity check and the snapshot: nothing is left to cancel.
        cancel_unlisted=0
        recorded_pid_state "$JOB_DIR/pid" "$pid" || cancel_unlisted=$?
        if [[ "$cancel_unlisted" -eq 1 ]]; then
          if [[ -e "$exit_path" || -L "$exit_path" ]]; then
            if read_exit_code "$exit_path"; then
              cancel_report already_finished "$RECORDED_EXIT" "already finished (exit $RECORDED_EXIT)"
            fi
            cancel_report already_finished null "already finished (invalid exit metadata)"
          fi
          cancel_report not_running null "not running (no live worker to cancel)"
        fi
      fi
      cancel_refuse "$CANCEL_REFUSAL_CODE" "$pid" "$CANCEL_REFUSAL_REASON"
    fi
    cancel_grp="$CANCEL_GROUP"
    [[ "$cancel_grp" =~ ^[1-9][0-9]*$ ]] ||
      cancel_refuse invalid-process-group "$pid" "process group '$cancel_grp' of job $CANCEL_JOB_ID worker PID $pid is not a positive number, so no signal was sent. End the job from its caller."
    # kill(2) accepting TERM is all signal_sent can claim, not that it was handled.
    if kill -TERM "-$cancel_grp" 2>/dev/null || kill -TERM "$pid" 2>/dev/null; then
      CANCEL_SIGNAL_SENT=true
    fi
    cancel_waited=0
    while [[ "$cancel_waited" -lt 5 ]]; do
      # finish_job records exit before publishing its completion inbox record.
      # Give the worker the full grace period to finish that cleanup as well.
      # A lost or damaged start file leaves the worker unidentified, not gone.
      cancel_identity=0
      recorded_pid_identity "$JOB_DIR/pid" "$pid" || cancel_identity=$?
      case "$cancel_identity" in 0|3|4) ;; *) break ;; esac
      sleep 1; cancel_waited=$((cancel_waited + 1))
    done
    # Checked again before SIGKILL: the worker may be gone and its PID reused.
    if recorded_pid_identity "$JOB_DIR/pid" "$pid"; then
      # The TERM trap did not fire in time; SIGKILL cannot be trapped, so no exit
      # gets recorded — force the group down and record the terminal state below.
      cancel_escalate=1
      if ! cancel_group_check "$pid" || [[ "$CANCEL_GROUP" != "$cancel_grp" ]]; then
        case "$CANCEL_REFUSAL_CODE" in
          worker-unlisted)
            # Gone after the identity check: no SIGKILL, and the checks below record it.
            cancel_unlisted=0
            recorded_pid_state "$JOB_DIR/pid" "$pid" || cancel_unlisted=$?
            [[ "$cancel_unlisted" -eq 1 ]] ||
              cancel_refuse worker-unlisted-after-term "$pid" "$(printf '%s, but the process list before SIGKILL does not show its worker PID %s and the worker is not confirmed gone, so no SIGKILL was sent and no exit status was recorded. End the job from its caller.' "$(cancel_term_prefix " to process group $cancel_grp of job $CANCEL_JOB_ID")" "$pid")"
            cancel_escalate=0 ;;
          process-list-unavailable)
            cancel_refuse process-list-unavailable-after-term "$pid" "$(printf '%s, and its worker PID %s is still running, but processes could not be listed again to confirm the group before SIGKILL, so no SIGKILL was sent and no exit status was recorded. End the job from its caller.' "$(cancel_term_prefix " to process group $cancel_grp of job $CANCEL_JOB_ID")" "$pid")" ;;
          *)
            cancel_refuse group-changed "$pid" "$(printf '%s, and its worker PID %s is still running, but the group changed before SIGKILL (%s), so no SIGKILL was sent and no exit status was recorded. End the job from its caller.' "$(cancel_term_prefix " to process group $cancel_grp of job $CANCEL_JOB_ID")" "$pid" "${CANCEL_GROUP_CHANGE:-it now holds processes that are not part of this job}")" ;;
        esac
      fi
      if [[ "$cancel_escalate" -eq 1 ]]; then
        kill -KILL "-$cancel_grp" 2>/dev/null || kill -KILL "$pid" 2>/dev/null || true
        sleep 1
      fi
    fi
    if [[ -e "$exit_path" || -L "$exit_path" ]]; then
      if read_exit_code "$exit_path"; then
        cancel_report cancelled "$RECORDED_EXIT" "cancelled (exit $RECORDED_EXIT)"
      else
        cancel_report cancelled null "cancelled (invalid exit metadata)"
      fi
    else
      # 137 says the worker is dead, so it is written only once that is known.
      cancel_state=0
      recorded_pid_state "$JOB_DIR/pid" "$pid" || cancel_state=$?
      [[ "$cancel_state" -ne 0 ]] || cancel_refuse not-terminated "$pid" "cancel could not terminate worker pid $pid"
      [[ "$cancel_state" -ne 2 ]] || cancel_refuse "$([[ -n "$PID_DOUBT" ]] && echo start-time-unclear || echo ps-unavailable)-after-term" "$pid" "$(printf '%s, but whether its worker PID %s stopped cannot be confirmed because %s, so no exit status was recorded. This does not mean the process is still running. Check it outside the sandbox with: omnilane jobs status %s' "$(cancel_term_prefix " to job $2")" "$pid" "$(pid_doubt_reason)" "$2")"
      [[ "$cancel_state" -ne 3 ]] || cancel_refuse invalid-start-time-after-term "$pid" "$(invalid_start_message "$2" "$JOB_DIR" "$pid" "$(cancel_term_prefix ""), but no exit status was recorded")"
      # The worker records its exit before it ends, so it may have written one after
      # the check above. Now that it is gone nothing else will, and it is kept.
      if [[ -e "$exit_path" || -L "$exit_path" ]]; then
        if read_exit_code "$exit_path"; then
          cancel_report cancelled "$RECORDED_EXIT" "cancelled (exit $RECORDED_EXIT)"
        fi
        cancel_report cancelled null "cancelled (invalid exit metadata)"
      fi
      publish_exit_file "$exit_path" 137
      cancel_report cancelled 137 "cancelled (exit 137)"
    fi ;;
  rm)
    [[ "$JSON_MODE" -eq 0 && $# -eq 2 ]] || usage
    select_job "$2"
    exit_path="$JOB_DIR/exit"
    # Refuse to delete a job whose worker is still alive: removing the directory
    # out from under a running worker would strand it writing into a deleted path.
    # A recorded exit (finished) or a dead pid (crashed worker) is safe to remove.
    if [[ ! -e "$exit_path" && ! -L "$exit_path" ]]; then
      if [[ -e "$JOB_DIR/pid" || -L "$JOB_DIR/pid" ]] && read_job_pid "$JOB_DIR/pid"; then
        rm_pid_state=0
        recorded_pid_state "$JOB_DIR/pid" "$RECORDED_PID" || rm_pid_state=$?
        [[ "$rm_pid_state" -ne 2 ]] || die 1 "$(ps_unusable_message "$RECORDED_PID" rm "$2")"
        [[ "$rm_pid_state" -ne 3 ]] || die 1 "$(invalid_start_message "$2" "$JOB_DIR" "$RECORDED_PID" "the job was not removed")"
        [[ "$rm_pid_state" -ne 0 ]] || die 1 "job is running (pid $RECORDED_PID); cancel it first"
      fi
    fi
    # select_job already proved $JOB_DIR is a real child dir, never a symlink.
    trash_job_dir "$JOB_DIR" || die 1 "could not move job $2 to the trash"
    echo "removed $2 (moved to $TRASH_BATCH)"
    exit 0 ;;
  result)
    [[ $# -eq 2 ]] || usage
    select_job "$2"
    read_cli_job_state "$JOB_DIR"
    case "$JOB_STATE" in
      running) die 1 "still running" ;;
      dead) die 1 "job is dead ($JOB_STATE_REASON); no recorded result available" ;;
      unknown) die 1 "job state is unknown ($JOB_STATE_REASON); no recorded result available" ;;
      invalid|removed) die 1 "$JOB_STATE_REASON" ;;
    esac
    rc="$JOB_STATE_EXIT"
    if [[ "$rc" -eq 137 || "$rc" -eq 143 ]]; then
      [[ "$JSON_MODE" -eq 1 ]] || print_isolation_notice
      python3 -I "$OMNILANE_REPO/scripts/lib/cancel_output.py" "$OMNILANE_HOME" "$2" "$rc" "$JSON_MODE" || true
      exit "$rc"
    fi
    if [[ "$JSON_MODE" -eq 1 ]]; then
      output_available=false
      stderr_available=false
      [[ -f "$JOB_DIR/out.txt" && ! -L "$JOB_DIR/out.txt" ]] && output_available=true
      [[ -s "$JOB_DIR/out.txt.stderr.log" && ! -L "$JOB_DIR/out.txt.stderr.log" ]] && stderr_available=true
      printf '{"schema_version":1,"command":"result","ok":true,"job":{"id":"%s","state":"done","exit_code":%s,"output_available":%s,"stderr_available":%s}}\n' \
        "$(json_escape "$2")" "$rc" "$output_available" "$stderr_available"
    else
      # Guarded cat: under set -e a missing out.txt must not eat the real exit code.
      print_isolation_notice
      [[ -f "$JOB_DIR/out.txt" && ! -L "$JOB_DIR/out.txt" ]] && cat "$JOB_DIR/out.txt"
      if [[ -s "$JOB_DIR/out.txt.stderr.log" && ! -L "$JOB_DIR/out.txt.stderr.log" ]]; then
        echo "--- stderr ---" >&2; cat "$JOB_DIR/out.txt.stderr.log" >&2
      fi
    fi
    exit "$rc" ;;
  prune)
    keep=100
    keep_given=0
    older_than=""
    apply=0
    shift
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --keep)
          [[ $# -ge 2 ]] || usage
          keep="$2"; keep_given=1; shift 2 ;;
        --older-than)
          [[ $# -ge 2 ]] || usage
          older_than="$2"; shift 2 ;;
        --apply)
          apply=1; shift ;;
        *) usage ;;
      esac
    done
    [[ "$keep" =~ ^(0|[1-9][0-9]{0,8})$ ]] || {
      echo "invalid --keep value (want 0..999999999)" >&2
      exit 2
    }
    cutoff=""
    if [[ -n "$older_than" ]]; then
      [[ "$older_than" =~ ^[1-9][0-9]{0,3}$ ]] || {
        die 2 "invalid --older-than value (want 1..9999 days)"
      }
      # Age comes from the timestamp embedded in the job id (local time, the
      # same clock that created it), not from mtime, which any tool can touch.
      # The fixed-width YYYYMMDD-HHMMSS format makes string comparison exact.
      if ! cutoff="$(date -v "-${older_than}d" +%Y%m%d-%H%M%S 2>/dev/null)" &&
         ! cutoff="$(date -d "${older_than} days ago" +%Y%m%d-%H%M%S 2>/dev/null)"; then
        die 1 "cannot compute --older-than cutoff on this host's date command"
      fi
      [[ "$cutoff" =~ ^[0-9]{8}-[0-9]{6}$ ]] || {
        die 1 "cannot compute --older-than cutoff on this host's date command"
      }
      # --older-than alone prunes purely by age; an explicit --keep composes
      # as AND (a job must be both beyond the keep window and old enough).
      [[ "$keep_given" -eq 1 ]] || keep=0
    fi
    completed=()
    if [[ -d "$JOBS" ]]; then
      for job_dir in "$JOBS"/*; do
        [[ -d "$job_dir" && ! -L "$job_dir" ]] || continue
        id="${job_dir##*/}"
        [[ "$id" =~ $JOB_ID_PATTERN ]] || continue
        [[ ! -e "$job_dir/native.lock" && ! -e "$job_dir/native.json" ]] || continue
        read_exit_code "$job_dir/exit" || continue
        completed+=("$id")
      done
    fi
    candidates=()
    index=0
    if [[ ${#completed[@]} -gt 0 ]]; then
      while IFS= read -r id; do
        index=$((index + 1))
        [[ "$index" -le "$keep" ]] && continue
        if [[ -n "$cutoff" ]]; then
          [[ "${id:0:15}" < "$cutoff" ]] || continue
        fi
        candidates+=("$id")
      done < <(printf '%s\n' "${completed[@]}" | sort -r)
    fi

    deleted=0
    # ${arr[@]} on an empty array is an unbound-variable error under set -u
    # on Bash 3.2, so an empty candidate list must never reach the loop.
    if [[ ${#candidates[@]} -gt 0 ]]; then
      for id in "${candidates[@]}"; do
        job_dir="$JOBS/$id"
        if [[ "$apply" -eq 0 ]]; then
          printf 'would move %s to the trash\n' "$id"
          continue
        fi
        # Re-check immediately before the move so a replaced path or a job whose
        # completion marker disappeared is never removed.
        if [[ -d "$job_dir" && ! -L "$job_dir" ]] &&
           read_exit_code "$job_dir/exit"; then
          trash_job_dir "$job_dir" || die 1 "could not move job $id to the trash"
          printf 'moved %s to the trash\n' "$id"
          deleted=$((deleted + 1))
        else
          printf 'skipped changed job %s\n' "$id" >&2
        fi
      done
    fi
    if [[ "$apply" -eq 1 ]]; then
      if [[ -n "$older_than" && "$keep_given" -eq 1 ]]; then
        printf '%s jobs moved to the trash; kept the newest %s completed jobs and everything newer than %s days\n' \
          "$deleted" "$keep" "$older_than"
      elif [[ -n "$older_than" ]]; then
        printf '%s jobs moved to the trash; completed jobs newer than %s days retained\n' \
          "$deleted" "$older_than"
      else
        printf '%s jobs moved to the trash; newest %s completed jobs retained\n' "$deleted" "$keep"
      fi
      [[ -z "$TRASH_BATCH" ]] || printf 'trash: %s\n' "$TRASH_BATCH"
    else
      printf '%s jobs eligible; rerun with --apply to move them to the trash\n' "${#candidates[@]}"
    fi ;;
  *) usage ;;
esac
