---
name: plane
description: "Manage Plane.so projects and work items using the `plane` CLI. List projects, create/update/search issues, manage cycles and modules, documentation pages and their file attachments, custom views, comments, and members. Configure supported self-hosted Forgejo repository links and explain passkey sign-in."
metadata: {"moltbot":{"requires":{"bins":["plane"],"env":["PLANE_API_KEY","PLANE_WORKSPACE"]},"primaryEnv":"PLANE_API_KEY","emoji":"✈️"}}
---

# Plane Skill

Interact with [Plane.so](https://plane.so) project management via the `plane` CLI. Supports both cloud and self-hosted instances.

## Installation

Install this version-controlled skill and CLI package from its checked-out
repository:

```bash
./install.sh
```

The installer creates only these symlinks, and refuses to replace a different
existing file or link:

- `~/.agents/skills/plane`
- `~/.codex/skills/plane`
- `~/.local/bin/plane`

The installed skill folders point to this checkout, so updating this file does
not require reinstalling or copying it. Codex automatically detects skill
changes; restart Codex if a change is not visible. See the
[official skill documentation](https://learn.chatgpt.com/docs/build-skills).
For automatic remote updates, run `./auto-update.sh enable` once per computer
(Linux/macOS with cron running), or install with `install-remote.sh --auto-update`.
The hourly updater reads published `origin/main` changes and fast-forwards only
a clean main checkout. `./update.sh` updates now; `./auto-update.sh disable` stops
the schedule. See [README.md](README.md#automatic-updates-on-other-computers).
This distributes published instructions; it does not derive them from server
code changes. Skill changes must be committed and pushed to the skill repository.

## Setup

Set environment variables:

```bash
export PLANE_API_KEY="your-api-key"
export PLANE_WORKSPACE="your-workspace-slug"
# Optional (defaults to https://api.plane.so, or set for self-hosted instance e.g. https://plane.devfor.link):
export PLANE_BASE_URL="https://api.plane.so"
```

Or configure persistently in `~/.config/plane/env`:

```bash
mkdir -p ~/.config/plane
cat << 'EOF' > ~/.config/plane/env
PLANE_API_KEY="your-api-key"
PLANE_WORKSPACE="your-workspace-slug"
PLANE_BASE_URL="https://plane.devfor.link"
EOF
```

Get your API key from: **Plane → Profile Settings → Personal Access Tokens**

The workspace slug is the URL path segment (e.g., for `https://app.plane.so/my-team/` or `https://plane.devfor.link/my-team/` the slug is `my-team`).

> [!NOTE]
> **API Routing Note:** Public API v1 routes (`/api/v1/workspaces/...`) are used for core entities (projects, issues, cycles, modules, members).
> Document Page CRUD, issue comments, project attachments, and project Custom Views use public API v1 routes with `X-Api-Key` authentication.

## Self-hosted Forgejo and passkeys

For repository/commit/PR linking or passkey sign-in, read
[references/self-hosted-app-features.md](references/self-hosted-app-features.md).
These extensions use browser sessions; `PLANE_API_KEY` does not authenticate
these endpoints. The CLI has no `forgejo`, repository-connection, or passkey
commands. Use the app for configuration; distinguish this webhook integration
from Gitea/Forgejo OAuth sign-in. Other Plane deployments may lack the extensions.

## Commands

### Current User

```bash
plane me                      # Show authenticated user info
```

### Workspace Members

```bash
plane members                 # List all workspace members (name, email, role, ID)
plane members invite someone@example.com          # Invite to workspace (workspace owner only)
plane members invite someone@example.com --role admin
```

### Project Members

```bash
plane members -p PROJECT_ID                       # List project members with roles
plane members add -p PROJECT_ID USER_ID           # Add a workspace user to a project
plane members add -p PROJECT_ID USER_ID --role admin
plane members update -p PROJECT_ID MEMBER_ROW_ID --role member   # Change project role
plane members remove -p PROJECT_ID MEMBER_ROW_ID                 # Remove from project
```

Roles are `admin`, `member`, or `guest` (API integers 20/15/5). The mutating
commands require the API key's user to be a **project admin** (not just a
workspace admin); `invite` requires **workspace owner**.

`update`/`remove` take the *project-member row ID*, which `members add` prints
as `member row id`. The public API does not expose that ID for members added
through the web UI — change or remove those memberships in the app.

> [!NOTE]
> The public API cannot change a project's visibility (`network` secret/public),
> publish/deploy settings, or workspace member roles — those are app-API/UI only.

### Projects

```bash
plane projects list                                      # List all projects
plane projects get PROJECT_ID                            # Get project details
plane projects create --name "My Project" --identifier "PROJ"  # Create project
```

### Work Items (Issues)

```bash
# List work items
plane issues list -p PROJECT_ID
plane issues list -p PROJECT_ID --priority high --assignee USER_ID

# Get details
plane issues get -p PROJECT_ID ISSUE_ID

# Create
plane issues create -p PROJECT_ID --name "Fix login bug" --priority high
plane issues create -p PROJECT_ID --name "Feature" --assignee USER_ID --label LABEL_ID

# Update
plane issues update -p PROJECT_ID ISSUE_ID --state STATE_ID --priority medium

# Assign to members
plane issues assign -p PROJECT_ID ISSUE_ID USER_ID_1 USER_ID_2

# Delete
plane issues delete -p PROJECT_ID ISSUE_ID

# Search across workspace
plane issues search "login bug"
```

### Comments

```bash
plane comments list -p PROJECT_ID -i ISSUE_ID            # List comments on a work item
plane comments list -p PROJECT_ID -i ISSUE_ID --all      # Show work item field activity
plane comments add -p PROJECT_ID -i ISSUE_ID "Looks good, merging now"  # Add a comment
```

List commands return one API page by default. Use `--all-pages` to fetch every
page, or pass the reported `next_cursor` with `--cursor` to continue manually.
These options also work with `comments list`, `issues search`, cycle/module
issue lists, `states`, `labels`, and `members`.

```bash
plane comments list -p PROJECT_ID -i ISSUE_ID --all-pages
plane issues list -p PROJECT_ID --cursor 100:1:0
```

### Cycles (Sprints)

```bash
plane cycles list -p PROJECT_ID                          # List cycles
plane cycles get -p PROJECT_ID CYCLE_ID                  # Get cycle details
plane cycles create -p PROJECT_ID --name "Sprint 1" --start 2026-01-27 --end 2026-02-10

# Manage work items in cycle
plane cycles issues -p PROJECT_ID -c CYCLE_ID            # List issues in cycle
plane cycles add-issue -p PROJECT_ID -c CYCLE_ID ISSUE_ID_1 ISSUE_ID_2   # Add issues to cycle
plane cycles remove-issue -p PROJECT_ID -c CYCLE_ID ISSUE_ID             # Remove issue from cycle
```

### Modules

```bash
plane modules list -p PROJECT_ID                         # List modules
plane modules get -p PROJECT_ID MODULE_ID                # Get module details
plane modules create -p PROJECT_ID --name "Auth Module" --description "Authentication features"

# Manage work items in module
plane modules issues -p PROJECT_ID -m MODULE_ID          # List issues linked to module
plane modules add-issue -p PROJECT_ID -m MODULE_ID ISSUE_ID_1 ISSUE_ID_2 # Link issues to module
plane modules remove-issue -p PROJECT_ID -m MODULE_ID ISSUE_ID           # Unlink issue from module
```

### Document Pages

```bash
plane pages list -p PROJECT_ID                           # List document pages in project
plane pages get -p PROJECT_ID PAGE_ID                    # Get page metadata & details
plane pages get -p PROJECT_ID PAGE_ID --content-only     # Output raw description_html content
plane pages create -p PROJECT_ID --name "Deploy Guide" --file docs/deployment.md --color "#2563EB"
plane pages update -p PROJECT_ID PAGE_ID --name "Updated Title" --file docs/deployment.md
plane pages attach -p PROJECT_ID PAGE_ID --file docs/deployment.pdf
plane pages attach -p PROJECT_ID PAGE_ID --file screenshot.png --embed
plane pages delete -p PROJECT_ID PAGE_ID                 # Delete a document page
```

### Self-hosted page API compatibility

Checked against `/mnt/dgst/volume/plane` commit `78bcf9195`, including the
public folder API extension. These are source capabilities; a Git commit/push does not establish
the deployed version. Older deployments may not expose the folder API.

- Public folder routes use
  `/api/v1/workspaces/{slug}/projects/{project_id}/page-folders/` with `X-Api-Key`.
  GET lists folders; POST with `{"name":"Specs"}` creates one. Append
  `{folder_id}/` for GET, PATCH (rename via `name`), or DELETE. Only `name` is
  writable; folder objects return `id`, `name`, `project`, and `workspace`.
  Active guests may read; members/admins may create/rename; only admins delete.
  Deletion preserves pages and clears folder assignments, including deleted pages.
- Public page create/update accepts `folder` (a folder UUID in the URL project)
  or null to remove the assignment. Deleted/foreign folders return HTTP 400.
  The CLI has no folder commands or folder option; use direct public API requests
  when folder operations are requested. App routes still require app sessions.
- `pages list` uses a queryset restricted to root pages (`parent` is null);
  `--all-pages` paginates that result, not the nested page hierarchy.
- Public page create/update accepts only `name`, `description_html`, `access`,
  `color`, `is_locked`, `archived_at`, `view_props`, `logo_props`, and `folder`.
  Unsupported fields return HTTP 400 (`Unsupported page fields`); do not send
  `parent`, ownership/audit fields, or `description_binary`.
- Page detail access requires active membership and an active link to the URL
  project. Private pages remain owner-only. Guests cannot access other owners'
  pages unless the project enables `guest_view_all_features`.

### File Attachments

```bash
# Attach a file to a supported project entity
plane assets upload -p PROJECT_ID --file docs/spec.pdf \
  --entity-type ISSUE_ATTACHMENT --entity-id ISSUE_ID

# Use --content-type only when the file type cannot be inferred
plane pages attach -p PROJECT_ID PAGE_ID --file diagram.bin \
  --content-type application/octet-stream
```

Uploads use Plane's presigned three-step flow. Supported entity types are
`ISSUE_ATTACHMENT`, `ISSUE_DESCRIPTION`, `COMMENT_DESCRIPTION`,
`PAGE_DESCRIPTION`, and `DRAFT_ISSUE_DESCRIPTION`. The server's configured
attachment MIME allowlist and file-size limit remain authoritative.

Use `--embed` only for JPEG, PNG, WebP, or GIF images. It appends a Plane
`image-component` to the page HTML with `src` set to the **asset ID**.
The checked self-hosted source also preserves absolute URLs and stored
`/api/assets/v2/...` paths, including their workspace/project scope on download.
Keep asset IDs for new CLI embeds for compatibility with older servers.

In the checked source, changing `description_html` clears stale Yjs binary/JSON
and publishes a restart notification to open editors; the next editor load
regenerates content from HTML. Older servers may lack this behavior. Verify
embedded images in the page editor after upload. Without `--embed`, the command
only associates the uploaded asset with the page.

### Custom Views

```bash
plane views list -p PROJECT_ID                           # List custom views in project
plane views get -p PROJECT_ID VIEW_ID                    # Get view details and query filters
plane views create -p PROJECT_ID --name "High Priority" --filters '{"priority": ["urgent", "high"]}'
plane views delete -p PROJECT_ID VIEW_ID                 # Delete a custom view
```

### States & Labels

```bash
plane states -p PROJECT_ID    # List workflow states (useful for getting state IDs)
plane labels -p PROJECT_ID    # List labels (legacy syntax)
plane labels list -p PROJECT_ID --all-pages
plane labels get -p PROJECT_ID LABEL_ID
plane labels create -p PROJECT_ID --name "Bug" --color "#EF4444" --description "Defects"
plane labels update -p PROJECT_ID LABEL_ID --name "Defect" --description ""
plane labels delete -p PROJECT_ID LABEL_ID
```

## Public API permissions

The merged server aligns state and label writes with app permissions: create,
update, and delete require `ProjectAdminPermission`. This permits an active
project admin, or an active workspace admin who also has active membership in
that project. Workspace admin status alone is insufficient. The CLI supports
label create/update/delete; states remain list-only. Label updates send only
supplied fields; use `--description ""` to clear a description. New label write
commands with top-level `-f json` return JSON without success banners.

Project member add/update validates that the target is an active workspace
member. On a permission or membership error, inspect the target project and
active memberships rather than retrying through app endpoints with an API key.

## Output Formats

Default output is a formatted table. Add `-f json` for raw JSON — it is a
top-level option, so it must come **before** the command name:

```bash
plane -f json projects list
plane -f json issues list -p PROJECT_ID
plane -f json pages list -p PROJECT_ID
plane -f json views list -p PROJECT_ID
```

## Typical Workflow

1. `plane projects list` — find your project ID
2. `plane states -p PROJECT_ID` — see available states
3. `plane members` — find member IDs for assignment
4. `plane issues create -p PROJECT_ID --name "Task" --priority high --assignee USER_ID`
5. `plane modules add-issue -p PROJECT_ID -m MODULE_ID ISSUE_ID` — organize issues into modules
6. `plane pages create -p PROJECT_ID --name "Architecture" --file docs/arch.md` — attach documentation
7. `plane comments add -p PROJECT_ID -i ISSUE_ID "Started working on this"`
