#!/usr/bin/env bash
# Bootstrap plane-agent-kit from Forgejo, then run the local symlink installer.
set -euo pipefail

REPOSITORY='https://forgejo.dgst.me/choihunchul/plane_mcp.git'
BRANCH='main'
DEFAULT_INSTALL_DIR="$HOME/.local/share/plane-agent-kit"
INSTALL_DIR=${PLANE_AGENT_KIT_DIR:-$DEFAULT_INSTALL_DIR}
AUTO_UPDATE=0
case ${1:-} in
  "") ;;
  --auto-update) AUTO_UPDATE=1 ;;
  *) printf 'usage: install-remote.sh [--auto-update]\n' >&2; exit 1 ;;
esac

fail() {
  printf 'install-remote.sh: %s\n' "$*" >&2
  exit 1
}

command -v git >/dev/null 2>&1 || fail 'Git is required. Install Git, configure Forgejo SSH access, then retry.'

parent_dir=$(dirname -- "$INSTALL_DIR")
base_name=$(basename -- "$INSTALL_DIR")
mkdir -p "$parent_dir"
parent_dir=$(CDPATH= cd -- "$parent_dir" && pwd -P)
INSTALL_DIR=$parent_dir/$base_name

if [ -L "$INSTALL_DIR" ]; then
  fail "refusing symlinked install directory: $INSTALL_DIR"
elif [ -e "$INSTALL_DIR" ]; then
  [ -d "$INSTALL_DIR/.git" ] || fail "existing path is not a Git checkout: $INSTALL_DIR"
  case $(git -C "$INSTALL_DIR" remote get-url origin) in
    "$REPOSITORY"|git@forgejo.dgst.me:choihunchul/plane_mcp.git|ssh://git@forgejo.dgst.me:2222/choihunchul/plane_mcp.git) ;;
    *) fail "existing checkout has a different origin: $INSTALL_DIR" ;;
  esac
  [ "$(git -C "$INSTALL_DIR" rev-parse --abbrev-ref HEAD)" = "$BRANCH" ] || fail "existing checkout is not on $BRANCH: $INSTALL_DIR"
  [ -z "$(git -C "$INSTALL_DIR" status --porcelain)" ] || fail "existing checkout has uncommitted changes: $INSTALL_DIR"
  printf 'updating: %s\n' "$INSTALL_DIR"
  git -C "$INSTALL_DIR" pull --ff-only origin "$BRANCH"
else
  printf 'cloning: %s\n' "$INSTALL_DIR"
  git clone --branch "$BRANCH" --depth 1 "$REPOSITORY" "$INSTALL_DIR"
fi

"$INSTALL_DIR/install.sh"
if [ "$AUTO_UPDATE" = 1 ]; then
  "$INSTALL_DIR/auto-update.sh" enable
fi
