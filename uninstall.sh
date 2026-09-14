#!/usr/bin/env bash
# Remove only symlinks that still point to this checked-out Plane agent kit.
set -euo pipefail

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
SKILL_SOURCE=$SCRIPT_DIR
CLI_SOURCE=$SCRIPT_DIR/scripts/plane
AGENTS_DEST=${HOME:?HOME must be set}/.agents/skills/plane
CODEX_DEST=${HOME:?HOME must be set}/.codex/skills/plane
CLI_DEST=${HOME:?HOME must be set}/.local/bin/plane

link_matches() {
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

remove_our_link() {
  local destination=$1 expected=$2
  if link_matches "$destination" "$expected"; then
    rm "$destination"
    printf 'removed: %s\n' "$destination"
  elif [ -e "$destination" ] || [ -L "$destination" ]; then
    printf 'left unchanged (not this package link): %s\n' "$destination" >&2
  else
    printf 'not installed: %s\n' "$destination"
  fi
}

remove_our_link "$AGENTS_DEST" "$SKILL_SOURCE"
remove_our_link "$CODEX_DEST" "$SKILL_SOURCE"
remove_our_link "$CLI_DEST" "$CLI_SOURCE"
