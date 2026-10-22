# plane-agent-kit

Version-controlled Plane CLI and agent skill for Linux and macOS. The CLI is a
single Python 3.8+ program using only the standard library. Installation uses
symlinks, so the agent skill and command always run the checked-out version.

## Contents

- `SKILL.md` — Plane instructions for compatible agents, including Codex
- `references/self-hosted-app-features.md` — Forgejo webhook setup, session-only API boundaries, and passkey guidance
- `scripts/plane` — zero-dependency Plane CLI
- `install.sh` — conservative, idempotent symlink installer
- `install-remote.sh` — clone/update bootstrapper for one-line installation
- `uninstall.sh` — removes only symlinks made by this checkout

## Install on a new computer

Requirements: Git, Bash, and Python 3.8 or newer.

Install or safely update using one command:

```bash
curl -fsSL https://forgejo.dgst.me/choihunchul/plane_mcp/raw/branch/main/install-remote.sh | bash
```

It clones the repository to `~/.local/share/plane-agent-kit`, or performs a
fast-forward-only update of that exact clean checkout, then runs `install.sh`.
Set `PLANE_AGENT_KIT_DIR` before the command to choose another checkout path.
It refuses symlinked directories, a different Git origin or branch, and dirty
checkouts. It does not configure credentials, MCP, or OAuth.

To inspect the bootstrap script before executing it:

```bash
curl -fsSLO https://forgejo.dgst.me/choihunchul/plane_mcp/raw/branch/main/install-remote.sh
less install-remote.sh
bash install-remote.sh
```

Manual installation remains available:

```bash
git clone ssh://git@forgejo.dgst.me:2222/choihunchul/plane_mcp.git plane-agent-kit
cd plane-agent-kit
./install.sh
```

The installer creates these absolute symlinks:

| Destination | Target |
| --- | --- |
| `~/.agents/skills/plane` | this checkout |
| `~/.codex/skills/plane` | this checkout |
| `~/.local/bin/plane` | `scripts/plane` in this checkout |

It is safe to run repeatedly: matching links are retained. If any destination
is an existing regular file, directory, broken link, or link to another target,
the installer stops without replacing it. Resolve that destination manually
before trying again.

Ensure `~/.local/bin` is in `PATH` for your shell, for example:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

## Configure Plane credentials

Credentials are deliberately not part of this repository. On each machine,
create a local file with restrictive permissions:

```bash
mkdir -p ~/.config/plane
chmod 700 ~/.config/plane
cat > ~/.config/plane/env <<'EOF'
PLANE_API_KEY="replace-with-your-personal-access-token"
PLANE_WORKSPACE="your-workspace-slug"
# Optional for self-hosted Plane. The public-cloud default is https://api.plane.so.
# PLANE_BASE_URL="https://plane.example.com"
EOF
chmod 600 ~/.config/plane/env
```

`scripts/plane` reads `PLANE_API_KEY`, `PLANE_WORKSPACE`, and optional
`PLANE_BASE_URL` from the environment; it also loads `~/.config/plane/env`.
Never commit this file, a token, or a copied local configuration. The supplied
`.gitignore` excludes common environment and credential file names.

## Verify

```bash
plane --help
plane me
```

`plane --help` verifies command availability without contacting Plane.
`plane me` verifies the configured credentials and workspace through the Plane
API.

## Update or remove

```bash
git pull
./install.sh

# Remove only links that still point to this exact checkout.
./uninstall.sh
```

## Automatic updates on other computers

Enable hourly updates during installation (Linux/macOS with a running cron
service):

```bash
curl -fsSL https://forgejo.dgst.me/choihunchul/plane_mcp/raw/branch/main/install-remote.sh | bash -s -- --auto-update
```

Run that command once on each computer. An existing checkout is updated first;
matching SSH and HTTPS origins are accepted. For an already updated checkout:

```bash
cd ~/.local/share/plane-agent-kit
./auto-update.sh enable
./auto-update.sh status
./update.sh                 # Update now
./auto-update.sh disable    # Disable before uninstalling
```

`./update.sh` prints an explicit result:

- `업데이트 완료: OLD → NEW` when a newer version was applied.
- `이미 최신 버전입니다. (COMMIT)` when local and remote versions match.
- `업데이트 실패: ...` on a refused or unsuccessful update (nonzero exit code).
- `업데이트 없음: 로컬 커밋이 원격보다 앞서 있습니다.` for unpushed local commits.

The user crontab checks `origin/main` every hour at minute 17. Existing unrelated
cron jobs are preserved. Updates require a clean `main` checkout and use
fast-forward only; local edits or diverged history stop the update without
resetting or stashing work. SSH updates require noninteractive key access;
HTTPS updates require noninteractive read access. Each attempt has a timeout,
and concurrent updater processes are locked out. The latest attempt is logged
to `~/.local/state/plane-agent-kit/update.log`.

Publish skill changes to this repository's `main` branch for other computers to
receive them. Symlinked CLI and skill paths follow the updated checkout without
reinstallation. Codex detects skill changes automatically; restart it if an
update is not visible. This distributes published skill/CLI updates; it does not
infer new instructions from changes to the Plane server or deploy the server.

## Optional: Official Plane Web MCP

The version-controlled CLI and skill are the primary workflow. Plane's official
Web MCP may be configured separately as a supplemental, interactive option
when it suits a particular client. Do not treat it as a replacement for this
kit. MCP configuration and OAuth authorization are intentionally manual and
are not performed by either installer; follow the current official Plane
documentation in the client where you enable it.

## License

MIT — see [LICENSE](LICENSE).
