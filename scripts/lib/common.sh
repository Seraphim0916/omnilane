#!/usr/bin/env bash
# omnilane shared helpers — sourced by dispatch.sh and runners.

OMNILANE_HOME="${OMNILANE_HOME:-$HOME/.omnilane}"
OMNILANE_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export OMNILANE_REPO

# Optional local overlay: proxies, auth wrappers, per-machine binaries.
# Publishable default is plain CLIs on PATH; power users add ~/.omnilane/local.sh.
# A pinned overlay digest means the parent dispatch already chose its overlay (a
# re-sign smoke uses a staged one). local.sh must not swap the path under that
# digest, or the worker refuses itself with "overlay changed after initial decision".
_omnilane_pinned_overlay="${OMNILANE_AA_OVERLAY_SHA256:+${OMNILANE_AA_TRANSPORT_OVERLAY:-}}"
[[ -f "$OMNILANE_HOME/local.sh" ]] && source "$OMNILANE_HOME/local.sh"
[[ -z "$_omnilane_pinned_overlay" ]] || export OMNILANE_AA_TRANSPORT_OVERLAY="$_omnilane_pinned_overlay"
unset _omnilane_pinned_overlay

# Homebrew Bash 5.3 can crash restoring an unset locale after $(LC_ALL=C ...).
# LC_CTYPE alone is not a restore target. Supply LANG without overriding LC_CTYPE.
if [[ -z "${LC_ALL:-}${LANG:-}" ]]; then
  # shellcheck disable=SC2034  # Read by i18n.sh in configure's shell only.
  OMNILANE_IMPLICIT_LOCALE=1
  export LANG=C
fi

strip_caller_claude_env() {
  # Claude plugin variables cancel Grok prompts; caller tokens must not reach other vendors.
  local name
  while IFS= read -r name; do
    case "$name" in
      CLAUDECODE|CLAUDE*|ANTHROPIC_*) unset "$name" ;;
    esac
  done < <(compgen -e)
  return 0
}

private_job_files() (
  # Only this subshell changes umask; vendor-created project files keep theirs.
  umask 077
  local path
  for path in "$@"; do
    if [[ ! -e "$path" ]]; then
      : >> "$path" || return $?
    fi
    chmod 600 "$path" || return $?
  done
)

# The unquoted backslash case pattern intentionally matches one backslash.
# shellcheck disable=SC1003
json_escape_loop() {
  local s="$1" out="" ch escaped code i
  for ((i = 0; i < ${#s}; i++)); do
    ch="${s:i:1}"
    case "$ch" in
      '"') out="$out\\\"" ;;
      \\) out="$out\\\\" ;;
      $'\b') out="$out\\b" ;;
      $'\f') out="$out\\f" ;;
      $'\n') out="$out\\n" ;;
      $'\r') out="$out\\r" ;;
      $'\t') out="$out\\t" ;;
      *)
        # Control characters are one byte in every ASCII-compatible encoding, so
        # no locale switch is needed. With LANG unset, Homebrew bash (libintl)
        # cannot restore a temporary LC_CTYPE: it warns once per character and
        # stays in C, which re-reads an earlier multibyte character by bytes.
        printf -v code '%d' "'$ch"
        if [[ "$code" -ge 0 && "$code" -lt 32 ]]; then
          printf -v escaped '\\u%04x' "$code"
          out="$out$escaped"
        else
          out="$out$ch"
        fi
        ;;
    esac
  done
  printf '%s' "$out"
}

# Escape bytes without decoding UTF-8 or passing the payload in argv.
json_escape_python() {
  printf '%s' "$1" | python3 -I -S -B -c '
import sys
table = [bytes((c,)) for c in range(256)]
for c in range(32):
    table[c] = b"\\u%04x" % c
for c, escaped in ((8, b"\\b"), (12, b"\\f"), (10, b"\\n"),
                   (13, b"\\r"), (9, b"\\t"), (34, b"\\\""), (92, b"\\\\")):
    table[c] = escaped
sys.stdout.buffer.write(b"".join(map(table.__getitem__, sys.stdin.buffer.read())))
' 2>/dev/null
}

# Python escapes bytes, the loop escapes characters as Bash decodes them now.
# They agree when no character can hold an ASCII trailing byte: in Big5, GBK and
# Shift_JIS a 0x5c trailing byte would be doubled. Variable names are not
# enough, because a failed setlocale keeps the previous encoding, so ask Bash.
# Measured with bash 3.2 as ${#} of c3 80, a4 5c, f0 9f 98 80, 95 5c:
#   C, POSIX, ISO8859-1: 2 2 4 2   UTF-8: 1 2 1 2   Big5: 2 1 4 1
#   GBK, GB18030: 1 1 2 1          Shift_JIS: 2 2 2 1   EUC: 1 1 3 2
# Python is used for UTF-8 (one character for four bytes, a4 5c split) and for
# one character per byte; any other answer uses the loop.
json_escape_python_locale() {
  local a=$'\xc3\x80' b=$'\xa4\x5c' c=$'\xf0\x9f\x98\x80' d=$'\x95\x5c'
  [[ ${#c} -eq 1 && ${#b} -eq 2 ]] || [[ "${#a} ${#b} ${#c} ${#d}" == "2 2 4 2" ]]
}

# The Bash loop is quadratic on Bash 3.2 and starting Python costs about 10 ms;
# from 1024 characters Python is measured faster in C and UTF-8 locales. Routing
# works without python3, so a missing or failing interpreter must use the loop.
json_escape() {
  local out
  if ((${#1} >= 1024)) && json_escape_python_locale && out="$(json_escape_python "$1")"; then
    printf '%s' "$out"
  else
    json_escape_loop "$1"
  fi
}

json_file_round_trip_valid() {
  local path="$1"
  local valid=1
  if [[ ! -f "$path" || -L "$path" ]]; then
    valid=0
  elif command -v python3 >/dev/null 2>&1; then
    python3 - "$path" <<'PY' >/dev/null 2>&1 || valid=0
import json
import pathlib
import sys

value = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
json.dumps(value, ensure_ascii=False, separators=(",", ":"))
PY
  elif command -v perl >/dev/null 2>&1; then
    perl -MJSON::PP -e '
      use strict;
      use warnings;
      my ($path) = @ARGV;
      open my $fh, "<", $path or die $!;
      local $/;
      my $value = decode_json(<$fh>);
      JSON::PP->new->canonical->encode($value);
    ' "$path" >/dev/null 2>&1 || valid=0
  else
    valid=0
  fi
  if [[ "$valid" -ne 1 ]]; then
    printf 'omnilane: JSON round-trip validation failed for %s\n' "$path" >&2
    return 1
  fi
}

file_sha256() {
  local path="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$path" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$path" | awk '{print $1}'
  else
    printf 'omnilane: no sha256sum/shasum available for worker provenance\n' >&2
    return 1
  fi
}

# Re-run the same provider-free AA decision immediately before a runner or one
# of its internal constituents/retries.  Inputs are cooperative workflow
# metadata; hashes detect mutation after dispatch but do not authenticate the
# operator or prove the provider's actual model identity.
aa_policy_gate() {
  local vendor="$1" model="$2" effort="$3" target_config="${4:-${OMNILANE_AA_TARGET_CONFIG:-}}"
  local policy_file="${OMNILANE_AA_POLICY_FILE:-$OMNILANE_REPO/config/aa-model-policy.json}" output rc=0
  local authorizer="${OMNILANE_AA_AUTHORIZER_CONTEXT-${OMNILANE_AA_CALLER_CONTEXT:-}}"
  local authorizer_sha="${OMNILANE_AA_AUTHORIZER_SHA256-${OMNILANE_AA_CALLER_SHA256:-}}"
  local args=()
  if [[ "$vendor" == "vote" && "${OMNILANE_AA_VOTE_PREFLIGHT:-0}" == "1" ]]; then
    return 0
  fi
  [[ -n "$policy_file" ]] || {
    echo 'omnilane: AA policy metadata missing before provider invocation' >&2
    return 3
  }
  args=(--registry "$policy_file" --vendor "$vendor" --model "$model" --effort "$effort")
  args+=(--runtime-executable "$(command -v "$(vendor_bin "$vendor")" || true)")
  [[ -z "${OMNILANE_AA_REGISTRY_SHA256:-}" ]] ||
    args+=(--expected-registry-sha256 "$OMNILANE_AA_REGISTRY_SHA256")
  [[ -z "$target_config" ]] || args+=(--target-config "$target_config")
  if [[ "${OMNILANE_AA_AUTHORIZER_HUMAN-${OMNILANE_AA_OPERATOR_ASSERTED_HUMAN:-0}}" == "1" ]]; then
    args+=(--operator-asserted-human)
  elif [[ -n "$authorizer" ]]; then
    args+=(--caller-context "$authorizer")
    [[ -z "$authorizer_sha" ]] ||
      args+=(--expected-caller-sha256 "$authorizer_sha")
  fi
  output="$(python3 "$OMNILANE_REPO/scripts/lib/aa_policy.py" "${args[@]}")" || rc=$?
  if [[ "$rc" -ne 0 ]]; then
    printf '%s\n' "$output" >&2
    return "$rc"
  fi
  if [[ -n "${OMNILANE_AA_CONTEXT_DIR:-}" ]]; then
    local child_path
    child_path="$(python3 - "$OMNILANE_REPO" "$OMNILANE_AA_CONTEXT_DIR" "$output" <<'AA_CHILD'
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]) / "scripts/lib"))
import aa_policy
decision = json.loads(sys.argv[3])
child = decision.get("child_context")
if child is not None:
    name = "aa-child-" + hashlib.sha256(aa_policy._json_line(child).encode()).hexdigest() + ".json"
    path = Path(sys.argv[2]) / name
    aa_policy.atomic_json(path, child)
    print(path)
AA_CHILD
)" || return $?
    export OMNILANE_AA_CALLER_CONTEXT="$child_path"
    export OMNILANE_AA_CALLER_SHA256=""
    if [[ -n "$child_path" ]]; then
      OMNILANE_AA_CALLER_SHA256="$(file_sha256 "$child_path")"
      export OMNILANE_AA_CALLER_SHA256
    fi
  fi
  return 0
}

resolve_timeout_cmd() {
  if command -v timeout &>/dev/null; then echo "timeout";
  elif command -v gtimeout &>/dev/null; then echo "gtimeout";
  else echo ""; fi
}

# Portable watchdog: timeout/gtimeout when present, perl alarm otherwise
# (stock macOS has perl but no coreutils timeout). Warns when neither exists
# so a hung vendor CLI cannot silently block forever.
run_with_timeout() { # seconds, command...
  local secs="$1"; shift
  # GNU timeout creates a nested process group. Under the whole-job supervisor,
  # keep calls in its isolated group so one outer signal reaches every runner.
  if [[ "${OMNILANE_JOB_SUPERVISED:-0}" == "1" ]]; then
    command -v perl &>/dev/null || {
      echo "omnilane: supervised timeout requires perl" >&2; return 125
    }
    local watchdog="$OMNILANE_REPO/scripts/lib/call-timeout.pl"
    [[ -f "$watchdog" ]] || {
      echo "omnilane: supervised per-call watchdog is unavailable" >&2; return 125
    }
    # A separate parent owns the deadline; a CLI cannot disable it with alarm(0)
    # or a SIGALRM handler. It stays in the outer group and retains exit 142.
    perl "$watchdog" "$secs" "$@"
    return $?
  fi
  local t; t="$(resolve_timeout_cmd)"
  if [[ -n "$t" ]]; then
    "$t" "$secs" "$@"
  elif command -v perl &>/dev/null; then
    perl -e 'alarm shift; exec @ARGV or die "exec: $!"' "$secs" "$@"
  else
    echo "omnilane: no timeout/gtimeout/perl — running without a watchdog" >&2
    "$@"
  fi
}

hash_str() { # stdin -> short stable token (sha256sum/shasum/cksum fallback)
  if command -v sha256sum &>/dev/null; then sha256sum | cut -c1-12
  elif command -v shasum &>/dev/null; then shasum | cut -c1-12
  else cksum | cut -d' ' -f1; fi
}

current_pid() { # Call with direct redirection; command substitution records its short-lived shell.
  if [[ -n "${BASHPID:-}" ]]; then printf '%s' "$BASHPID"
  else (exec sh -c 'printf %s "$PPID"'); fi
}

write_current_pid_file() {
  local path="$1" tmp="${1}.tmp.$$-$RANDOM" start_tmp="${1}.start.tmp.$$-$RANDOM"
  local old_umask rc=0 pid="" start="" reason start_rc
  old_umask="$(umask)"
  umask 077
  current_pid > "$tmp" || rc=$?
  if [[ "$rc" -eq 0 ]]; then pid="$(cat "$tmp")" || rc=$?; fi
  if [[ "$rc" -eq 0 ]]; then
    if start="$(pid_file_start_time "$pid" "$PS_START_LIMIT")"; then
      printf '%s\n' "$start" > "$start_tmp" || rc=$?
    else
      start_rc=$?
      rc=1
      reason="omnilane: could not read the start time of PID $pid with ps, so this job did not start: it could never be signalled safely. A sandbox usually causes this; rerun outside the sandbox (from a normal terminal, or by approving the unsandboxed run)."
      [[ "$start_rc" -ne "$PS_TIMED_OUT" ]] || reason="omnilane: ps did not answer within ${PS_START_LIMIT}s for the start time of PID $pid, so this job did not start: it could never be signalled safely."
      echo "$reason" >&2
      # `jobs result` reads this file; a background worker's stderr goes elsewhere.
      printf '%s\n' "$reason" >> "${path%/*}/out.txt.stderr.log" 2>/dev/null || true
    fi
  fi
  umask "$old_umask"
  if [[ "$rc" -eq 0 ]]; then mv "$start_tmp" "${path}.start" || rc=$?; fi
  if [[ "$rc" -ne 0 ]]; then
    rm "$tmp" "$start_tmp" 2>/dev/null || true
    return "$rc"
  fi
  # The PID file is the publish point. Published the other way round, a reader
  # would take a new job for an older one that recorded no start time.
  mv "$tmp" "$path" || {
    rc=$?
    rm "$tmp" "${path}.start" 2>/dev/null || true
    return "$rc"
  }
}

# Written in place, the exit file is empty between its truncation and the write,
# and a reader then takes the job for one with an invalid exit. The rename
# publishes it whole. Only the temporary this call created is removed.
publish_exit_file() { # path, exit code
  local path="$1" tmp="${1}.tmp.$$-$RANDOM" old_umask rc=0
  [[ ! -d "$path" ]] || return 1
  old_umask="$(umask)"
  umask 077
  if (set -C; : > "$tmp") 2>/dev/null; then
    printf '%s\n' "$2" > "$tmp" || rc=$?
    if [[ "$rc" -eq 0 ]]; then mv "$tmp" "$path" || rc=$?; fi
    if [[ "$rc" -ne 0 ]]; then rm "$tmp" 2>/dev/null || true; fi
  else
    rc=1
  fi
  umask "$old_umask"
  return "$rc"
}

# On Linux ps adds the start ticks of a process to the boot time in /proc/stat, and the
# kernel moves that boot time whenever the system clock is stepped. The same process can
# then show another second, so the text alone does not identify it there. The ticks since
# boot (field 22 of /proc/PID/stat) never change; the boot id tells one boot from another.
# Both follow the ps text in a record. Systems without this /proc keep the text alone.
PROC_ROOT=/proc
linux_start_ticks() { # pid -> linux:<boot id>:<start ticks>
  local pid="$1" boot line
  local -a fields=()
  [[ -r "$PROC_ROOT/sys/kernel/random/boot_id" ]] || return 1
  boot="$(cat "$PROC_ROOT/sys/kernel/random/boot_id" 2>/dev/null)" || return 1
  [[ "$boot" =~ ^[0-9a-f-]{36}$ ]] || return 1
  line="$(cat "$PROC_ROOT/$pid/stat" 2>/dev/null)" || return 1
  # The command name in field 2 may hold spaces and parentheses: count from the last ")".
  read -r -a fields <<< "${line##*)}" || return 1
  [[ "${fields[19]:-}" =~ ^[0-9]+$ ]] || return 1
  printf 'linux:%s:%s\n' "$boot" "${fields[19]}"
}

print_start_record() { # pid, ps text
  local ticks
  if ticks="$(linux_start_ticks "$1")"; then printf '%s %s\n' "$2" "$ticks"
  else printf '%s\n' "$2"; fi
}

# Shared with the wait in jobs.sh, which is one Perl process. start_verdict: 1 same
# process, 0 another one, undef when it cannot tell: the ticks of the live process cannot
# be read, or a record without ticks (from an older omnilane) is one second off on Linux.
# A stepped clock does that to the same process, but a reused PID can look the same.
# shellcheck disable=SC2016
START_TIME_PERL='
  use Time::Local ();
  sub start_second {
    my %month; @month{qw(Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec)} = (0 .. 11);
    $_[0] =~ /\A[A-Z][a-z]{2} ([A-Z][a-z]{2}) +(\d{1,2}) (\d\d):(\d\d):(\d\d) (\d{4})\z/ && exists $month{$1} or return undef;
    my @at = ($5, $4, $3, $2, $month{$1}, $6);
    return scalar eval { Time::Local::timegm(@at) };
  }
  sub start_verdict {
    my ($recorded, $live) = @_;
    my ($had, $has) = map { / (linux:\S+)\z/ ? $1 : undef } $recorded, $live;
    return defined $has ? ($had eq $has ? 1 : 0) : undef if defined $had;
    $live =~ s/ linux:\S+\z//;
    return 1 if $live eq $recorded;
    return 0 unless defined $has;
    my ($one, $two) = (start_second($recorded), start_second($live));
    return defined $one && defined $two && abs($one - $two) <= 1 ? undef : 0;
  }
'
same_start_record() { # recorded, live -> 0 same process, 1 another one, 2 cannot tell
  local recorded="$1" live="$2" rc=0
  if [[ "$recorded" == *" linux:"* ]]; then
    [[ "$live" == *" linux:"* ]] || return 2
    [[ "${recorded##* }" == "${live##* }" ]] || return 1
    return 0
  fi
  [[ "$recorded" != "${live% linux:*}" ]] || return 0
  [[ "$live" == *" linux:"* ]] || return 1
  # The texts differ here, so this is 1 or 2. Without a perl that runs it is 2.
  perl -e "$START_TIME_PERL"' exit(defined start_verdict(@ARGV) ? 1 : 2)' "$recorded" "$live" 2>/dev/null || rc=$?
  [[ "$rc" -eq 1 ]] || return 2
  return 1
}

process_start_time() { # pid -> ps(1) start timestamp, with the start ticks on Linux
  local pid="$1" value
  [[ "$pid" =~ ^[1-9][0-9]{0,9}$ ]] || return 1
  value="$(LC_ALL=C ps -o lstart= -p "$pid" 2>/dev/null)" || return 1
  value="${value#"${value%%[![:space:]]*}"}"
  value="${value%"${value##*[![:space:]]}"}"
  [[ -n "$value" ]] || return 1
  print_start_record "$pid" "$value"
}

# The text of start times is compared, so writer and reader must agree on the
# zone. process_start_time keeps the caller's zone: session records rely on it.
# ps can hang. A query answers unknown after PS_QUERY_LIMIT seconds. Starting a job
# waits PS_START_LIMIT, because failing a job on a loaded machine costs more than
# the wait. A timeout returns PS_TIMED_OUT, which is 128 + SIGALRM.
PS_QUERY_LIMIT=5
PS_START_LIMIT=30
PS_TIMED_OUT=142
pid_file_start_time() { # pid [seconds]
  local pid="$1" limit="${2:-$PS_QUERY_LIMIT}" value
  [[ "$pid" =~ ^[1-9][0-9]{0,9}$ ]] || return 1
  # alarm survives exec, and so would an inherited SIG_IGN, so the handler is reset first.
  value="$(TZ=UTC LC_ALL=C perl -e '$SIG{ALRM} = "DEFAULT"; alarm shift; exec { $ARGV[0] } @ARGV; exit 126' \
    "$limit" ps -o lstart= -p "$pid" 2>/dev/null)" || {
    local rc=$?
    # Without a perl that runs there is no limit, as before this limit existed: the foreground path needs no perl.
    # 126 can also be a ps that cannot be executed. Then ps fails here too, and whatever status it gives comes back.
    [[ "$rc" -eq 127 || "$rc" -eq 126 ]] || return "$rc"
    value="$(TZ=UTC LC_ALL=C ps -o lstart= -p "$pid" 2>/dev/null)" || return $?
  }
  value="${value#"${value%%[![:space:]]*}"}"
  value="${value%"${value##*[![:space:]]}"}"
  [[ -n "$value" ]] || return 1
  print_start_record "$pid" "$value"
}

# dispatch refuses on this answer, and tests/run.sh reports it, so the two cannot disagree.
can_record_start_time() { pid_file_start_time "$$" "$PS_START_LIMIT" >/dev/null; }

# kill -0 answers this without ps, even where a sandbox blocks ps. A number beyond the PID range is no process either.
pid_is_gone() { # pid
  local answer
  answer="$(LC_ALL=C kill -0 "$1" 2>&1)" && return 1
  [[ "$answer" == *"No such process"* || "$answer" == *"arguments must be process or job IDs"* ]]
}

# PID_DOUBT says why the answer is 2: empty for ps, "ticks" when the start ticks of the live
# process cannot be read, "second" for the record of an older omnilane that is one second off.
PID_DOUBT=""
recorded_pid_identity() { # pid file, pid -> 0 same process, 1 gone or reused, 2 cannot tell, 3 invalid start file, 4 no start file (older job), 5 PID file removed meanwhile
  local path="$1" pid="$2" start_path="${1}.start" size recorded live same=0
  local LC_ALL=C
  PID_DOUBT=""
  if [[ ! -e "$start_path" && ! -L "$start_path" ]]; then
    [[ -e "$path" || -L "$path" ]] && return 4
    return 5
  fi
  # jobs list comes here once per job directory. A gone process has no identity to
  # compare, so it needs neither the start file nor ps; a refused probe needs both.
  pid_is_gone "$pid" && return 1
  if [[ ! -f "$start_path" || -L "$start_path" ]]; then
    [[ -e "$path" || -L "$path" ]] || return 5
    return 3
  fi
  size="$(wc -c 2>/dev/null < "$start_path" | tr -d '[:space:]')" || size=""
  if ! recorded="$(cat "$start_path" 2>/dev/null)" || [[ -z "$size" ]]; then
    [[ -e "$path" || -L "$path" ]] || return 5
    return 3
  fi
  [[ "$size" -le 129 && "$recorded" =~ ^[\ -~]{1,128}$ ]] || return 3
  if ! live="$(pid_file_start_time "$pid")"; then
    # ps can fail on this PID and still answer for others, so its failure says
    # nothing about the process. Only kill -0 can show that it is gone.
    pid_is_gone "$pid" && return 1
    return 2
  fi
  same_start_record "$recorded" "$live" || same=$?
  [[ "$same" -eq 2 ]] || return "$same"
  pid_is_gone "$pid" && return 1
  # shellcheck disable=SC2034 # jobs.sh reads it.
  if [[ "$recorded" == *" linux:"* ]]; then PID_DOUBT=ticks; else PID_DOUBT=second; fi
  return 2
}

older_pid_state() { # pid with no recorded start time -> 0 alive, 1 dead, 2 cannot tell
  kill -0 "$1" 2>/dev/null && return 0
  pid_is_gone "$1" && return 1
  # A sandbox can refuse kill -0 as well. It blocks ps there too, and only then
  # is a failed probe not evidence that the process is gone.
  pid_file_start_time "$$" >/dev/null && return 1
  return 2
}

process_parent_pid() {
  local pid="$1" value
  [[ "$pid" =~ ^[1-9][0-9]{0,9}$ ]] || return 1
  value="$(LC_ALL=C ps -o ppid= -p "$pid" 2>/dev/null)" || return 1
  value="${value//[[:space:]]/}"
  [[ "$value" =~ ^[1-9][0-9]{0,9}$ ]] || return 1
  printf '%s\n' "$value"
}

read_session_entry() { # path -> SESSION_ENTRY_{PID,START,ID}
  local path="$1" fields rest
  SESSION_ENTRY_PID=""
  SESSION_ENTRY_START=""
  SESSION_ENTRY_ID=""
  [[ -f "$path" && ! -L "$path" ]] || return 1
  fields="$(perl -MJSON::PP -e '
    use strict;
    use warnings;
    my ($path) = @ARGV;
    my $size = -s $path;
    die "invalid size\n" unless defined($size) && $size <= 4096;
    open my $fh, "<", $path or die $!;
    local $/;
    my $entry = decode_json(<$fh>);
    close $fh or die $!;
    die "invalid entry\n" unless ref($entry) eq "HASH";
    my ($pid, $start, $id) = @{$entry}{qw(pid start_time session_id)};
    die "invalid pid\n" if ref($pid) || !defined($pid) || $pid !~ /\A[1-9][0-9]{0,9}\z/;
    die "invalid start\n" if ref($start) || !defined($start) ||
      $start !~ /\A[ -~]{1,128}\z/;
    die "invalid session\n" if ref($id) || !defined($id) ||
      $id !~ /\A[A-Za-z0-9._:-]{1,256}\z/;
    print "$pid\t$start\t$id";
  ' "$path" 2>/dev/null)" || return 1
  SESSION_ENTRY_PID="${fields%%$'\t'*}"
  rest="${fields#*$'\t'}"
  [[ "$rest" != "$fields" ]] || return 1
  SESSION_ENTRY_START="${rest%%$'\t'*}"
  SESSION_ENTRY_ID="${rest#*$'\t'}"
  [[ "$SESSION_ENTRY_ID" != "$rest" ]] || return 1
}

prune_stale_session_entries() {
  local sessions="$OMNILANE_HOME/sessions" entry live_start same
  [[ -d "$sessions" && ! -L "$sessions" ]] || return 0
  for entry in "$sessions"/*.json; do
    [[ -f "$entry" && ! -L "$entry" ]] || continue
    read_session_entry "$entry" || continue
    same=1
    if live_start="$(process_start_time "$SESSION_ENTRY_PID")"; then
      same=0
      same_start_record "$SESSION_ENTRY_START" "$live_start" || same=$?
    fi
    if [[ "$same" -eq 1 ]]; then
      rm "$entry" 2>/dev/null || true
    fi
  done
}

find_foreman_session() { # dispatch pid -> nearest live Claude foreman session
  local pid="$1" sessions="$OMNILANE_HOME/sessions"
  local parent start entry hops=0
  [[ "$pid" =~ ^[1-9][0-9]{0,9}$ ]] || return 1
  [[ -d "$sessions" && ! -L "$sessions" ]] || return 1
  prune_stale_session_entries

  while [[ "$hops" -lt 128 ]]; do
    parent="$(process_parent_pid "$pid")" || return 1
    [[ "$parent" =~ ^[1-9][0-9]{0,9}$ && "$parent" != "$pid" ]] || return 1
    start="$(process_start_time "$parent")" || return 1
    entry="$sessions/$parent.json"
    if read_session_entry "$entry" &&
       [[ "$SESSION_ENTRY_PID" == "$parent" ]] &&
       same_start_record "$SESSION_ENTRY_START" "$start"; then
      printf '%s\n' "$SESSION_ENTRY_ID"
      return 0
    fi
    pid="$parent"
    hops=$((hops + 1))
  done
  return 1
}

# ---- Vendor registry (single source of truth) ---------------------------
# Two vendor kinds. CLI-agent vendors run a local binary (see vendor_bin).
# Direct-API vendors are OpenAI-compatible /chat/completions endpoints driven
# by run-openai-compat.sh (curl + an API key, no CLI). To add an
# OpenAI-compatible vendor: add its name to OMNILANE_DIRECT_API_VENDORS, add a
# vendor_api_spec row, add a runners/run-<name>.sh wrapper, and a model row in
# configure.sh. Every validation site derives from these lists.
OMNILANE_CLI_VENDORS="codex claude grok gemini kimi qwen opencode"
OMNILANE_DIRECT_API_VENDORS="openrouter deepseek zai mistral groq cerebras"

# Pipe-joined vendor alternations for =~ checks and JSON metadata regexes.
# _OVERRIDE covers what --vendor may pin (no exec/off); _ALT adds the "exec"
# bring-your-own gate. Built from the lists above — the single source of truth.
OMNILANE_OVERRIDE_VENDOR_ALT=""
for _omnilane_v in $OMNILANE_CLI_VENDORS $OMNILANE_DIRECT_API_VENDORS; do
  OMNILANE_OVERRIDE_VENDOR_ALT="${OMNILANE_OVERRIDE_VENDOR_ALT:+$OMNILANE_OVERRIDE_VENDOR_ALT|}$_omnilane_v"
done
unset _omnilane_v
# shellcheck disable=SC2034  # consumed by jobs.sh/dispatch.sh which source this file
OMNILANE_VENDOR_ALT="$OMNILANE_OVERRIDE_VENDOR_ALT|exec"

# Direct-API vendor -> "BASE_URL_DEFAULT|KEY_ENV|MODEL_HINT". Base URL is
# overridable per vendor via <VENDOR>_BASE_URL (e.g. DEEPSEEK_BASE_URL).
vendor_api_spec() {
  case "$1" in
    openrouter) echo "https://openrouter.ai/api/v1|OPENROUTER_API_KEY|anthropic/claude-sonnet-4" ;;
    deepseek)   echo "https://api.deepseek.com|DEEPSEEK_API_KEY|deepseek-chat" ;;
    zai)        echo "https://api.z.ai/api/openai/v1|ZAI_API_KEY|glm-4.6" ;;
    mistral)    echo "https://api.mistral.ai/v1|MISTRAL_API_KEY|devstral-latest" ;;
    groq)       echo "https://api.groq.com/openai/v1|GROQ_API_KEY|qwen/qwen3.6-27b" ;;
    cerebras)   echo "https://api.cerebras.ai/v1|CEREBRAS_API_KEY|qwen-3-32b" ;;
    *)          echo "" ;;
  esac
}

vendor_is_direct_api() { # 0 if vendor is an OpenAI-compatible direct-API vendor
  local _v
  # Exact token match — a substring `case` would accept adjacent-pair strings
  # like "openrouter deepseek".
  for _v in $OMNILANE_DIRECT_API_VENDORS; do [[ "$1" == "$_v" ]] && return 0; done
  return 1
}

omnilane_known_vendor() { # 0 if vendor is dispatchable (CLI, direct-API, or exec)
  local _v
  for _v in $OMNILANE_CLI_VENDORS $OMNILANE_DIRECT_API_VENDORS exec; do
    [[ "$1" == "$_v" ]] && return 0
  done
  return 1
}

vendor_bin() { # vendor -> binary (honors local.sh overrides)
  case "$1" in
    codex)  echo "${CODEX_BIN:-codex}" ;;
    claude) echo "${CLAUDE_BIN:-claude}" ;;
    grok)   echo "${GROK_BIN:-grok}" ;;
    gemini) echo "${AGY_BIN:-agy}" ;;
    kimi)   echo "${KIMI_BIN:-kimi}" ;;
    qwen)   echo "${QWEN_BIN:-qwen}" ;;
    opencode) echo "${OPENCODE_BIN:-opencode}" ;;
    *)      echo "" ;;
  esac
}

vendor_available() {
  # "exec" is the bring-your-own-gate vendor: the model field is a script path,
  # checked at dispatch time (the chain resolver cannot see it here).
  # "vote" is the built-in multi-model panel: needs >=2 voters, checked at dispatch.
  [[ "$1" == "exec" || "$1" == "vote" ]] && return 0
  # Direct-API vendors have no CLI: available iff curl and their API key exist.
  if vendor_is_direct_api "$1"; then
    local spec key_env
    spec="$(vendor_api_spec "$1")"
    key_env="${spec#*|}"; key_env="${key_env%%|*}"
    command -v curl >/dev/null 2>&1 && [[ -n "${!key_env:-}" ]]
    return
  fi
  local b; b="$(vendor_bin "$1")"
  [[ -n "$b" ]] && command -v "$b" >/dev/null 2>&1
}

expand_home_path() {
  case "$1" in
    \~/*) printf '%s' "$HOME/${1#\~/}" ;;
    *)    printf '%s' "$1" ;;
  esac
}

# Depth guard: a dispatched worker must not fan out again (quota-burn chains).
depth_guard() {
  local depth="${OMNILANE_DEPTH:-0}"
  [[ "$depth" =~ ^(0|[1-9][0-9]{0,8})$ ]] || {
    echo "omnilane: invalid OMNILANE_DEPTH (want 0..999999999)" >&2
    exit 2
  }
  if [[ "$depth" -ge 1 ]]; then
    echo "omnilane: refusing nested dispatch (OMNILANE_DEPTH=$depth)" >&2
    exit 86
  fi
}

# Same-cwd serial lock for codex: two concurrent `codex exec` in one repo
# corrupt the job index and cross-pollute pytest. mkdir is the portable lock.
read_lock_owner() {
  local path="$1" size value length
  local LC_ALL=C
  LOCK_OWNER_VALUE=""
  [[ -f "$path" && ! -L "$path" ]] || return 1
  size="$({ wc -c < "$path"; } 2>/dev/null | tr -d '[:space:]')" || return 2
  [[ "$size" =~ ^[0-9]+$ && "$size" -le 11 ]] || return 2
  value="$(cat "$path" 2>/dev/null)" || return 2
  length="${#value}"
  [[ "$size" -eq "$length" || "$size" -eq $((length + 1)) ]] || return 2
  [[ "$value" =~ ^[1-9][0-9]{0,9}$ ]] || return 2
  LOCK_OWNER_VALUE="$value"
}

prepare_private_store() { # path, diagnostic label
  local store_root="$1" store_label="$2"
  mkdir -p "$OMNILANE_HOME" || return 1
  if [[ -L "$store_root" || ( -e "$store_root" && ! -d "$store_root" ) ]]; then
    echo "omnilane: unsafe $store_label path (want real directory): $store_root" >&2
    return 1
  fi
  [[ -d "$store_root" ]] || mkdir -m 700 "$store_root" || return 1
  [[ -d "$store_root" && ! -L "$store_root" ]] || {
    echo "omnilane: $store_label changed while preparing it" >&2
    return 1
  }
  chmod 700 "$store_root" || return 1
}

OMNILANE_THREAD_NAME_PATTERN='^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$'

omnilane_valid_thread_name() {
  [[ "${1:-}" =~ $OMNILANE_THREAD_NAME_PATTERN ]]
}

prepare_threads_store() {
  prepare_private_store "$OMNILANE_HOME/threads" "thread store"
}

read_thread_state() { # path, expected name; populates THREAD_STATE_*
  local path="$1" expected_name="$2" fields separator=$'\034'
  THREAD_STATE_NAME=""
  THREAD_STATE_VENDOR=""
  THREAD_STATE_MODEL=""
  THREAD_STATE_EFFORT=""
  THREAD_STATE_WORKDIR=""
  THREAD_STATE_SESSION_ID=""
  THREAD_STATE_TURNS=""
  THREAD_STATE_LAST_JOB_ID=""
  THREAD_STATE_CREATED=""
  THREAD_STATE_UPDATED=""

  [[ -f "$path" && ! -L "$path" ]] || return 1
  fields="$(perl -MJSON::PP -e '
    use strict;
    use warnings;
    my ($path, $expected) = @ARGV;
    my $size = -s $path;
    die "invalid size\n" unless defined($size) && $size > 0 && $size <= 16384;
    open my $fh, "<", $path or die $!;
    local $/;
    my $state = decode_json(<$fh>);
    die "invalid state\n" unless ref($state) eq "HASH";
    my @string_keys = qw(name vendor model effort workdir session_id last_job_id created updated);
    for my $key (@string_keys) {
      my $value = $state->{$key};
      die "invalid $key\n" if !defined($value) || ref($value) || $value =~ /[\x00-\x1f\x7f]/;
    }
    die "wrong name\n" unless $state->{name} eq $expected;
    die "invalid name\n" unless $state->{name} =~ /\A[A-Za-z0-9][A-Za-z0-9._-]{0,63}\z/;
    die "invalid vendor\n" unless $state->{vendor} =~ /\A[a-z][a-z0-9-]*\z/;
    die "invalid session\n" unless $state->{session_id} =~ /\A[A-Za-z0-9._:-]{1,256}\z/;
    die "invalid turns\n" if ref($state->{turns}) || ($state->{turns} // "") !~ /\A[1-9][0-9]{0,8}\z/;
    die "invalid job id\n" unless $state->{last_job_id} =~ /\A[0-9]{8}-[0-9]{6}-[0-9]+-[0-9]+\z/;
    for my $key (qw(created updated)) {
      die "invalid timestamp\n" unless $state->{$key} =~ /\A[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\z/;
    }
    die "field too long\n" if length($state->{model}) > 512 || length($state->{effort}) > 128 || length($state->{workdir}) > 4096;
    binmode STDOUT, ":encoding(UTF-8)";
    print join(chr(28), map { $state->{$_} } qw(name vendor model effort workdir session_id turns last_job_id created updated));
  ' "$path" "$expected_name" 2>/dev/null)" || return 1

  # shellcheck disable=SC2034 # globals consumed by dispatch.sh and jobs.sh
  IFS="$separator" read -r THREAD_STATE_NAME THREAD_STATE_VENDOR \
    THREAD_STATE_MODEL THREAD_STATE_EFFORT THREAD_STATE_WORKDIR \
    THREAD_STATE_SESSION_ID THREAD_STATE_TURNS THREAD_STATE_LAST_JOB_ID \
    THREAD_STATE_CREATED THREAD_STATE_UPDATED <<< "$fields"
  [[ -n "$THREAD_STATE_UPDATED" ]]
}

prepare_inbox_store() {
  prepare_private_store "$OMNILANE_HOME/inbox" "inbox store"
}

prepare_lock_store() {
  local lock_root="$OMNILANE_HOME/locks"
  mkdir -p "$OMNILANE_HOME"
  if [[ -L "$lock_root" || ( -e "$lock_root" && ! -d "$lock_root" ) ]]; then
    echo "omnilane: unsafe lock store path (want a real directory): $lock_root" >&2
    exit 1
  fi
  [[ -d "$lock_root" ]] || mkdir -m 700 "$lock_root"
  [[ -d "$lock_root" && ! -L "$lock_root" ]] || {
    echo "omnilane: lock store changed while preparing it" >&2
    exit 1
  }
  chmod 700 "$lock_root"
}

write_lock_owner() {
  local path="$1" tmp="${1}.tmp.$$-$RANDOM" old_umask rc=0
  old_umask="$(umask)"
  umask 077
  current_pid > "$tmp" || rc=$?
  umask "$old_umask"
  if [[ "$rc" -eq 0 ]] && ln "$tmp" "$path" 2>/dev/null; then
    rm "$tmp"
    return 0
  fi
  rm "$tmp" 2>/dev/null || true
  return 1
}

acquire_cwd_lock() { # vendor, workdir — the lock keys on the TARGET dir, not $PWD
  local vendor="$1" dir="${2:-$PWD}" key lockdir waited=0 owner owner_state
  local empty_since=-1 empty_grace="${OMNILANE_LOCK_EMPTY_GRACE:-10}"
  local lock_timeout="${OMNILANE_LOCK_TIMEOUT:-600}"
  [[ "$empty_grace" =~ ^(0|[1-9][0-9]{0,5})$ ]] || {
    echo "omnilane: invalid OMNILANE_LOCK_EMPTY_GRACE (want 0..999999)" >&2
    exit 2
  }
  [[ "$lock_timeout" =~ ^[1-9][0-9]{0,5}$ ]] || {
    echo "omnilane: invalid OMNILANE_LOCK_TIMEOUT (want 1..999999)" >&2
    exit 2
  }
  dir="$(cd "$dir" 2>/dev/null && pwd -P)" || dir="$2"
  key="$(printf '%s' "$dir" | hash_str)-$vendor"
  lockdir="$OMNILANE_HOME/locks/$key"
  prepare_lock_store
  while ! mkdir "$lockdir" 2>/dev/null; do
    # Steal the lock if its owner is gone (crash / kill -9 leaves the dir behind).
    owner=""
    owner_state="empty"
    if [[ -e "$lockdir/pid" || -L "$lockdir/pid" ]]; then
      if read_lock_owner "$lockdir/pid"; then
        owner="$LOCK_OWNER_VALUE"
        owner_state="valid"
      else
        owner_state="invalid"
      fi
    fi
    if [[ "$owner_state" == "invalid" ]]; then
      rm "$lockdir/pid" 2>/dev/null || true
      if rmdir "$lockdir" 2>/dev/null; then
        continue
      fi
    elif [[ "$owner_state" == "valid" ]] && ! kill -0 "$owner" 2>/dev/null; then
      rm "$lockdir/pid" 2>/dev/null || true
      if rmdir "$lockdir" 2>/dev/null; then
        continue
      fi
    elif [[ "$owner_state" == "empty" ]]; then
      [[ "$empty_since" -ge 0 ]] || empty_since="$waited"
      if [[ $((waited - empty_since)) -ge "$empty_grace" ]]; then
        # The creator normally writes pid immediately after mkdir. A lock that
        # stays empty beyond the grace period is an interrupted acquisition.
        rmdir "$lockdir" 2>/dev/null || true
        empty_since=-1
        continue
      fi
    else
      empty_since=-1
    fi
    if [[ "$waited" -ge "$lock_timeout" ]]; then
      echo "omnilane: lock timeout for $vendor in $dir; advise/read-only tasks may use a different --workdir to avoid this lock" >&2
      exit 87
    fi
    sleep 2; waited=$((waited + 2))
  done
  # Real subshell PID, not $$: in a backgrounded subshell $$ is the (soon-dead)
  # parent, which would make the live lock look stale and steal-able.
  # If an empty lock was reclaimed while this process was descheduled, never
  # overwrite the replacement owner's PID when execution resumes.
  if ! write_lock_owner "$lockdir/pid"; then
    echo "omnilane: lost lock ownership for $vendor in $dir" >&2
    exit 87
  fi
  read_lock_owner "$lockdir/pid" || {
    echo "omnilane: invalid owner metadata after lock acquisition" >&2
    exit 87
  }
  OMNILANE_LOCK_OWNER="$LOCK_OWNER_VALUE"
  OMNILANE_LOCKDIR="$lockdir"
  if [[ -n "${OMNILANE_COMPLETED+x}" ]]; then
    trap 'omnilane_exit_trap $? release_cwd_lock' EXIT
  else
    trap 'release_cwd_lock' EXIT
  fi
}

# Bash 3.2 runs an EXIT trap with $? = 0 after a set -u abort, so a trap whose
# last command succeeds turns the abort into exit 0. Scripts that opt in call
# omnilane_track_completion early and omnilane_mark_completed just before every
# successful exit; an exit status of 0 without that mark becomes 1.
# Usage: trap 'omnilane_exit_trap $? CMD...' EXIT
omnilane_track_completion() { OMNILANE_COMPLETED=0; }
omnilane_mark_completed() { OMNILANE_COMPLETED=1; }
omnilane_exit_trap() {
  local rc="$1"
  shift
  trap - EXIT
  if [[ "$rc" -eq 0 && "${OMNILANE_COMPLETED:-0}" -ne 1 ]]; then
    rc=1
  fi
  if [[ $# -gt 0 ]]; then "$@"; fi
  exit "$rc"
}

release_cwd_lock() {
  [[ -n "${OMNILANE_LOCKDIR:-}" ]] || return 0
  # Only the recorded owner may remove the lock — a stale-steal may have
  # handed this path to a newer job.
  read_lock_owner "$OMNILANE_LOCKDIR/pid" || return 0
  [[ "$LOCK_OWNER_VALUE" == "${OMNILANE_LOCK_OWNER:-}" ]] || return 0
  rm "$OMNILANE_LOCKDIR/pid" 2>/dev/null || true
  rmdir "$OMNILANE_LOCKDIR" 2>/dev/null || true
}

# Historical transport budgets mirrored by prompt_transport.py. Dispatch uses
# the three-tier planner before any runner. These checks are backstops for
# already-planned payloads; task text is never shortened by dispatch.
prompt_cap_bytes() { # vendor [session_mode] -> prints the byte limit
  local vendor="$1" session_mode="${2:-single-shot}"
  if [[ "$vendor" == "gemini" ]]; then
    # agy 1.4.2 measured 2026-10-18: 184605 bytes arrived intact; truncation
    # began around 192000 bytes. On Linux agy gets the prompt as one argv
    # argument: MAX_ARG_STRLEN is 131072 bytes including NUL.
    if [[ "$(uname -s)" == "Linux" ]]; then echo 130000; else echo 180000; fi
    return 0
  fi
  # The first live message carries the worker rules and is held to 102400.
  if [[ "$session_mode" == "live" ]]; then echo 102400; return 0; fi
  if [[ "$(uname -s)" == "Linux" ]]; then
    case "$vendor" in opencode|kimi|qwen) echo 131071; return 0 ;; esac
  fi
  case "$vendor" in
    claude) echo 102400 ;;
    vote) echo 100000 ;;
    *) echo 140000 ;;
  esac
}

# Runners that put the worker rules in front of the task send them inside the
# same limit; the others send the task bytes alone.
prompt_counts_worker_rules() { # vendor [session_mode]
  [[ "${2:-single-shot}" != "live" ]] || return 0
  case "$1" in claude|codex|grok|gemini) return 0 ;; *) return 1 ;; esac
}

worker_rules_bytes() {
  local header
  printf -v header '%s\n%s\n\n' "$OMNILANE_WORKER_RULES_MARKER" "$OMNILANE_WORKER_RULES"
  printf '%s' "$header" | wc -c | tr -d ' '
}

prompt_too_long_message() { # vendor size cap
  echo "omnilane: task is $2 bytes as sent to $1; limit is $3 bytes. No worker was started and nothing was cut. Put the long content in a file and give its absolute path in the task." >&2
}

enforce_prompt_cap() { # file vendor [session_mode]
  local f="$1" vendor="$2" session_mode="${3:-single-shot}" size cap
  size=$(wc -c < "$f") || return 2
  size=$((size))
  cap="$(prompt_cap_bytes "$vendor" "$session_mode")"
  if [[ "$size" -gt "$cap" ]]; then
    prompt_too_long_message "$vendor" "$size" "$cap"
    return 2
  fi
}

validate_gemini_task_size() {
  local size cap
  size=$(wc -c < "$1"); size=$((size + $(worker_rules_bytes)))
  cap="$(prompt_cap_bytes gemini)"
  if [[ "$size" -gt "$cap" ]]; then prompt_too_long_message gemini "$size" "$cap"; return 2; fi
}

# Inside a job, job-worker.sh overrides this so a task copy over its cap is
# refused; only files outside the job's private copy directory (vote's generated
# Round 2 prompt, or a runner run by hand) are still cut here.
# Cut points move to UTF-8 character boundaries (head back, tail forward) so a
# multibyte character is never split; job-worker.sh owned_prompt_operation
# carries the same algorithm and must stay byte-identical with this one.
truncate_payload() { # file, cap_bytes
  local f="$1" cap="${2:-140000}" size
  size=$(wc -c < "$f")
  size=$((size))
  if [[ "$size" -gt "$cap" ]]; then
    python3 -I -S -B -c '
import sys
path, cap = sys.argv[1], int(sys.argv[2])
data = open(path, "rb").read()
head = cap * 7 // 10
while head > 0 and data[head] & 0xC0 == 0x80:
    head -= 1
tail = len(data) - cap // 4
while tail < len(data) and data[tail] & 0xC0 == 0x80:
    tail += 1
dropped = tail - head
marker = "\n\n--- TRUNCATED (original: %d bytes, cap %d, dropped %d bytes) ---\n\n" % (len(data), cap, dropped)
with open(path + ".tmp", "wb") as out:
    out.write(data[:head] + marker.encode() + data[tail:])
sys.stderr.write("omnilane: warning: prompt %s is %d bytes, over the %d-byte cap; dropped %d middle bytes\n" % (path, len(data), cap, dropped))
' "$f" "$cap" || return 1
    mv "$f.tmp" "$f"
  fi
}

OMNILANE_WORKER_RULES_MARKER='[omnilane worker rules]'
# No quote characters: fixtures and logs re-split the worker argv with shlex.
OMNILANE_WORKER_RULES='You are an omnilane worker. Do this task yourself. Do not call dispatch.sh or omnilane route, and do not use the sub-agent tools of your own host (for example Agent/Task, spawn_agent, spawn_subagent) to hand any part of it to another agent. Do not bypass an explicit permission or safety denial. A substitute that stays within the limit, a tool a hook directs you to, and unaffected authorized work may continue. If you cannot continue within the limits, report the exact error.'

# The task file stays byte-identical (task.txt is the preserved record); the
# runner sends a sibling copy with the rules in front. Rebuilding it from the
# task each time keeps a retried candidate from stacking the header.
worker_prompt_file() { # task file -> prints the file to send
  local f="$1" out="$1.worker" tmp
  if [[ -L "$out" || ( -e "$out" && ! -f "$out" ) ]]; then
    echo "omnilane: unsafe worker prompt path" >&2
    return 125
  fi
  # mktemp creates a new, unique file (O_EXCL): a planted name next to the
  # task cannot turn the redirect into a write onto task.txt itself.
  tmp="$(umask 077; mktemp "$out.XXXXXX")" || return 125
  if { printf '%s\n%s\n\n' "$OMNILANE_WORKER_RULES_MARKER" "$OMNILANE_WORKER_RULES"; cat "$f"; } > "$tmp" &&
    mv -f "$tmp" "$out"; then
    printf '%s\n' "$out"
  else
    rm "$tmp" 2>/dev/null || true
    return 125
  fi
}

strip_ansi() { # file
  sed -i '' 's/\x1b\[[0-9;]*m//g' "$1" 2>/dev/null || sed -i 's/\x1b\[[0-9;]*m//g' "$1" 2>/dev/null || true
}
