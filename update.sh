#!/usr/bin/env bash
# Update only this clean checkout from its configured Plane kit origin.
set -euo pipefail

main() {
  local kit_dir branch origin git_dir
  kit_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
  branch=$(git -C "$kit_dir" symbolic-ref --quiet --short HEAD)
  [ "$branch" = main ] || { printf '업데이트 실패: expected main branch\n' >&2; return 1; }
  origin=$(git -C "$kit_dir" remote get-url origin)
  case "$origin" in
    https://forgejo.dgst.me/choihunchul/plane_mcp.git|git@forgejo.dgst.me:choihunchul/plane_mcp.git|ssh://git@forgejo.dgst.me:2222/choihunchul/plane_mcp.git) ;;
    *) printf '업데이트 실패: unexpected origin; refusing update\n' >&2; return 1 ;;
  esac
  [ -z "$(git -C "$kit_dir" status --porcelain)" ] || {
    printf '업데이트 실패: local changes present; refusing update\n' >&2; return 1;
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
        print('업데이트 건너뜀: 다른 업데이트가 진행 중입니다.')
        sys.exit(0)
    repo = sys.argv[2]
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=10')
    def git(*args, capture=False):
        return subprocess.run(['git', '-C', repo, *args], env=env, check=True,
                              timeout=120, stdout=subprocess.PIPE if capture else None, text=True)
    try:
        before = git('rev-parse', 'HEAD', capture=True).stdout.strip()
        git('fetch', '--quiet', 'origin', 'main')
        remote = git('rev-parse', 'refs/remotes/origin/main', capture=True).stdout.strip()
        if before == remote:
            print(f'이미 최신 버전입니다. ({before[:8]})')
            sys.exit(0)
        # Fast-forward only: no rebase, reset, stash, or execution of merge hooks.
        git('-c', 'core.hooksPath=/dev/null', 'merge', '--quiet', '--ff-only', 'refs/remotes/origin/main')
        after = git('rev-parse', 'HEAD', capture=True).stdout.strip()
        if before == after:
            print(f'업데이트 없음: 로컬 커밋이 원격보다 앞서 있습니다. ({after[:8]})')
        else:
            print(f'업데이트 완료: {before[:8]} → {after[:8]}')
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as exc:
        print(f'업데이트 실패: {exc}', file=sys.stderr)
        sys.exit(1)
PY
}

main "$@"
