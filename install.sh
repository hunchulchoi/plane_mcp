#!/usr/bin/env bash
# Install this checked-out Plane agent kit through conservative symlinks.
set -euo pipefail

fail() {
  printf 'install.sh: %s\n' "$*" >&2
  exit 1
}

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SKILL_SOURCE=$SCRIPT_DIR
CLI_SOURCE=$SCRIPT_DIR/scripts/plane
AGENTS_DEST=${HOME:?HOME must be set}/.agents/skills/plane
CODEX_DEST=${HOME:?HOME must be set}/.codex/skills/plane
CLI_DEST=${HOME:?HOME must be set}/.local/bin/plane

[ -f "$CLI_SOURCE" ] || fail "missing CLI source: $CLI_SOURCE"

link_matches() {
  # Compare a symlink's resolved parent and final component without GNU readlink -f.
  # The installer creates absolute links, while this also accepts equivalent relative links.
  local destination=$1 expected=$2 raw candidate resolved_parent resolved
  [ -L "$destination" ] || return 1
  raw=$(readlink "$destination") || return 1
  case $raw in
    /*) candidate=$raw ;;
    *) candidate=$(dirname -- "$destination")/$raw ;;
  esac
  [ -e "$candidate" ] || return 1
  resolved_parent=$(CDPATH= cd -P -- "$(dirname -- "$candidate")" 2>/dev/null && pwd -P) || return 1
  resolved=$resolved_parent/$(basename -- "$candidate")
  [ "$resolved" = "$expected" ]
}

check_parent() {
  local parent=$1
  if [ -e "$parent" ] && [ ! -d "$parent" ]; then
    fail "parent exists but is not a directory: $parent"
  fi
}

check_destination() {
  local destination=$1 expected=$2
  if [ -L "$destination" ]; then
    link_matches "$destination" "$expected" || fail "refusing to replace different symlink: $destination -> $(readlink "$destination")"
  elif [ -e "$destination" ]; then
    fail "refusing to replace existing non-symlink: $destination"
  fi
}

install_link() {
  local destination=$1 expected=$2
  if [ -L "$destination" ]; then
    printf 'already installed: %s -> %s\n' "$destination" "$expected"
  else
    ln -s "$expected" "$destination"
    printf 'installed: %s -> %s\n' "$destination" "$expected"
  fi
}

# Perform every validation before making a filesystem change.
check_parent "$(dirname -- "$AGENTS_DEST")"
check_parent "$(dirname -- "$CODEX_DEST")"
check_parent "$(dirname -- "$CLI_DEST")"
check_destination "$AGENTS_DEST" "$SKILL_SOURCE"
check_destination "$CODEX_DEST" "$SKILL_SOURCE"
check_destination "$CLI_DEST" "$CLI_SOURCE"

mkdir -p "$(dirname -- "$AGENTS_DEST")" "$(dirname -- "$CODEX_DEST")" "$(dirname -- "$CLI_DEST")"
install_link "$AGENTS_DEST" "$SKILL_SOURCE"
install_link "$CODEX_DEST" "$SKILL_SOURCE"
install_link "$CLI_DEST" "$CLI_SOURCE"
