# shellcheck shell=bash
# One cause and one next step for an unusable Python, shared by every entry point.
# Read-only commands call this, so it must not leave a bytecode cache behind.
python_problem() {
  local hint="omnilane needs Python 3.9 or newer (macOS: xcode-select --install; Debian/Ubuntu: apt-get install python3)"
  if ! command -v python3 >/dev/null 2>&1; then
    printf 'python3 is not installed; %s\n' "$hint"
  elif PYTHONDONTWRITEBYTECODE=1 python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
    return 0
  elif PYTHONDONTWRITEBYTECODE=1 python3 -c '' >/dev/null 2>&1; then
    printf 'python3 is older than 3.9; %s\n' "$hint"
  else
    # macOS ships a python3 placeholder that only works with the developer tools.
    printf 'python3 does not start; %s\n' "$hint"
  fi
  return 1
}

# require_python EXIT_CODE: stop once, before Python itself can print anything.
require_python() {
  local problem
  problem="$(python_problem)" || {
    echo "omnilane: $problem. Then run this again." >&2
    exit "$1"
  }
}
