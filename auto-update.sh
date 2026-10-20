#!/usr/bin/env bash
# Opt in/out of hourly updates on Linux/macOS using the user's crontab.
set -euo pipefail
umask 077

KIT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
MARKER='# plane-agent-kit-auto-update'
ACTION=${1:-status}

fail() { printf 'auto-update.sh: %s\n' "$*" >&2; exit 1; }
case "$ACTION" in enable|disable|status) ;; *) fail 'usage: ./auto-update.sh [enable|disable|status]' ;; esac
command -v crontab >/dev/null 2>&1 || fail 'crontab is required; enable your OS cron service first'

TEMP_DIR=$(mktemp -d)
trap 'rm -rf "$TEMP_DIR"' EXIT
if ! LC_ALL=C crontab -l > "$TEMP_DIR/current" 2> "$TEMP_DIR/error"; then
  if ! python3 - "$TEMP_DIR/error" <<'PY'
import pathlib
import sys
message = pathlib.Path(sys.argv[1]).read_text().lower()
sys.exit(0 if 'no crontab for' in message else 1)
PY
  then
    cat "$TEMP_DIR/error" >&2
    fail 'cannot read existing crontab; no changes made'
  fi
fi

python3 - "$TEMP_DIR/current" "$TEMP_DIR/next" "$MARKER" <<'PY'
import pathlib
import sys
lines = pathlib.Path(sys.argv[1]).read_text().splitlines()
pathlib.Path(sys.argv[2]).write_text(''.join(line + '\n' for line in lines if not line.endswith(sys.argv[3])))
PY

if [ "$ACTION" = status ]; then
  if cmp -s "$TEMP_DIR/current" "$TEMP_DIR/next"; then
    printf 'automatic updates: disabled\n'
  else
    printf 'automatic updates: enabled (hourly)\n'
  fi
  exit 0
fi

if [ "$ACTION" = enable ]; then
  LOG_DIR=${HOME:?HOME must be set}/.local/state/plane-agent-kit
  case "$KIT_DIR$LOG_DIR" in *%*|*$'\n'*) fail 'cron paths cannot contain percent signs or newlines' ;; esac
  mkdir -p "$LOG_DIR"
  chmod 700 "$LOG_DIR"
  python3 - "$KIT_DIR/update.sh" "$LOG_DIR/update.log" "$MARKER" >> "$TEMP_DIR/next" <<'PY'
import shlex
import sys
script, log = map(shlex.quote, sys.argv[1:3])
# Explicit PATH supports system Git and Homebrew on macOS.
print(f'17 * * * * PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin /bin/bash {script} > {log} 2>&1 {sys.argv[3]}')
PY
fi

crontab "$TEMP_DIR/next"
printf 'automatic updates: %s\n' "$ACTION"
