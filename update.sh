#!/usr/bin/env bash
# Update only this clean checkout from its configured Plane kit origin.
set -euo pipefail

main() {
  local kit_dir branch origin git_dir
  kit_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
  branch=$(git -C "$kit_dir" symbolic-ref --quiet --short HEAD)
  [ "$branch" = main ] || { printf 'update.sh: expected main branch\n' >&2; return 1; }
  origin=$(git -C "$kit_dir" remote get-url origin)
  case "$origin" in
    https://forgejo.dgst.me/choihunchul/plane_mcp.git|git@forgejo.dgst.me:choihunchul/plane_mcp.git|ssh://git@forgejo.dgst.me:2222/choihunchul/plane_mcp.git) ;;
    *) printf 'update.sh: unexpected origin; refusing update\n' >&2; return 1 ;;
  esac
  [ -z "$(git -C "$kit_dir" status --porcelain)" ] || {
    printf 'update.sh: local changes present; refusing update\n' >&2; return 1;
  }
  git_dir=$(git -C "$kit_dir" rev-parse --absolute-git-dir)
  # Run under a process lock; an interrupted updater cannot leave a stale lock.
  python3 - "$git_dir/plane-agent-kit-update.lock" "$kit_dir" <<'PY'
import fcntl
import os
import subprocess
import sys

with open(sys.argv[1], 'a') as lock:
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('update.sh: another update is running; skipped')
        sys.exit(0)
    repo = sys.argv[2]
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=10')
    def git(*args):
        return subprocess.run(['git', '-C', repo, *args], env=env, check=True, timeout=120)
    try:
        git('fetch', '--quiet', 'origin', 'main')
        # Fast-forward only: no rebase, reset, stash, or execution of merge hooks.
        git('-c', 'core.hooksPath=/dev/null', 'merge', '--ff-only', 'refs/remotes/origin/main')
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        print(f'update.sh: update stopped: {exc}', file=sys.stderr)
        sys.exit(1)
PY
}

main "$@"
