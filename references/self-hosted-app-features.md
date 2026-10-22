# Self-hosted Forgejo links and passkeys

## Compatibility

These are extensions of the self-hosted Plane fork, not assumed capabilities
of Plane Cloud or other installations. Source: Plane commits `0dff4ae43`
(passkeys), `8e486500b` (Forgejo API/UI), and `be2ed7515` (live settings route
and admin menu). On 2026-10-22, they were deployed at
`https://plane.devfor.link`; DB migrations `0127_passkey` and `0128_forgejo`
were applied. This is a dated deployment observation, not a claim about another
server or a later deployment. Check the target instance when support is unclear.

The CLI continues to use public `/api/v1/...` endpoints with `X-Api-Key`.
Forgejo connection management and passkeys require browser sessions. Do not
retry their app endpoints with an API key or invent CLI commands for them.

## Connect a Forgejo repository

1. In Plane, open **Workspace settings → Integrations → Forgejo**
   (`/{workspaceSlug}/settings/integrations/`). The user must be an active
   workspace admin and an active member of the selected, unarchived project.
2. Choose the project, enter `https://forgejo.example.com/owner/repo`, and
   connect. HTTPS with an optional port is supported; instance URL subpaths
   are unsupported. No Forgejo API token is required.
3. Copy the generated webhook URL and secret. The secret appears only on
   creation; listing connections does not reveal it.
4. In that Forgejo repository, open **Settings → Webhooks → Add webhook →
   Forgejo** (Gitea type also works). Set **POST**, **application/json**, the
   generated URL and secret, enable **Push** and **Pull Request** events,
   and activate the webhook.
5. Include a complete Plane work item key in a commit message or a PR
   title/body, for example `fix: PROJ-123 session expiry`. A later matching
   delivery adds the commit/PR URL to the work item's existing **Links** section.

A project/repository pair can be connected once. To connect one repository to
multiple projects, create separate mappings and separate Forgejo webhooks.

### Behavior and limits

- Matching is case insensitive and scoped to the mapped project's identifier
  and work item number. Draft, triage, archived and deleted work items are
  excluded. Multiple referenced work items can receive the same link.
- PR links show open/closed/merged status and update on later PR deliveries.
  Removing a key from the PR text does not remove existing links. Older PR
  events with an older source timestamp do not overwrite newer status.
- Only delivered push/PR events are processed. Existing history is not
  backfilled. Work item workflow states and Forgejo issues/comments are not
  synchronized. Plane makes no outbound Forgejo API calls.
- Exact raw JSON bodies are verified using HMAC-SHA256 via
  `X-Forgejo-Signature` or `X-Gitea-Signature`. The repository URL must match
  the configured mapping; link URLs are derived from that mapping. Delivery
  IDs are deduplicated per mapping (body SHA256 fallback when no ID is sent).
- Maximum body: 2 MiB; maximum commits per event: 2000. Webhooks have a
  separate limit of 120 requests/minute per mapping and sender IP.
- Disconnecting stops future deliveries and deletes that mapping's delivery
  receipts. Existing work item links remain. Remove the unused Forgejo webhook
  too. To replace a secret, reconnect and update both the webhook URL and
  secret in Forgejo; reconnecting the same repository resumes existing PR links.

### Session API reference

These routes require the app session and normal Plane origin checks, except
for the signature-authenticated incoming webhook. They are not public API v1
routes and cannot be called with `PLANE_API_KEY` alone.

| Method | Route | Result |
| --- | --- | --- |
| GET | `/api/workspaces/{slug}/forgejo-repositories/` | Accessible mappings, project name, webhook URL, last received time; no secret |
| POST | `/api/workspaces/{slug}/forgejo-repositories/` | Body: `{"project_id":"uuid","repository_url":"https://host/owner/repo"}`; returns 201 with one-time secret; duplicate pair 409 |
| DELETE | `/api/workspaces/{slug}/forgejo-repositories/{id}/` | Disconnect; 204 |
| POST | `/api/integrations/forgejo/{id}/webhook/` | Signed event; `{"linked":N}`, `{"duplicate":true}`, or `{"ignored":true}` |

### Troubleshooting

- No Integrations menu: verify workspace admin role and target server version.
  The settings route/menu requires `be2ed7515` or equivalent; the API alone
  does not establish that the web app exposes configuration.
- Empty project selector: join an active project using the authorized account.
- Connection creation fails: check URL format, active project membership and
  duplicate mapping. Archived projects cannot be newly connected.
- Use the connection's **Last received** field and Forgejo's webhook delivery
  log. Invalid signature: 403; repository mismatch or malformed event: 400;
  oversized body: 413; rate limit: 429. Missing/disconnected mappings: 404.
  Redeliver after correcting configuration; successful duplicate deliveries
  are safe. An accepted event with `linked: 0` can simply have no eligible key.
- The receipt timestamp proves an accepted supported event was processed, not
  that every commit or PR reference matched. No links appear before delivery.

## Passkey sign-in

Use an existing login method first, then **Profile settings → Security →
Passkeys** (`/settings/profile/security`) to register a real device credential.
On later visits choose **Sign in with a passkey**. Device biometric/PIN or
security-key user verification is required. No Forgejo account is needed.

- `WEB_URL` must use the canonical HTTPS app origin; its hostname is the
  WebAuthn relying-party ID. HTTP localhost is allowed for development.
  A hostname change requires re-registering passkeys.
- Removing a passkey prevents later sign-in with it; existing sessions remain.
- `/auth/passkeys/` lists the current user's credentials; DELETE
  `/auth/passkeys/{id}/` revokes one. POST ceremonies use
  `/auth/passkeys/register/{options,verify}/` and
  `/auth/passkeys/login/{options,verify}/`. These are app authentication flows,
  not API-key or CLI authentication.
- All writes, including anonymous sign-in, require the CSRF cookie/token from
  `/auth/get-csrf-token/` with `X-CSRFTOKEN`. WebAuthn challenges are one-use,
  session-bound, and expire after five minutes. Use the real browser/device
  ceremony rather than trying to synthesize credentials with the CLI.
