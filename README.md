# Mali Creation Automated Marketing Agent

A safety-first FastMCP server for organic Facebook Page marketing through Graph API **v27.0**. It retrieves Page posts, generates bilingual copy and branded 1080×1080 designs, previews or schedules posts, and records campaign activity in SQLite. It does **not** create or manage paid advertisements.

## Safety defaults

Real publishing requires both `ENABLE_PUBLISHING=true` **and** `DRY_RUN=false`. The supplied `.env.example` keeps `ENABLE_PUBLISHING=false` and `DRY_RUN=true`. During development and tests, all publishing is either dry-run or mocked. Tokens are loaded from `.env`, never returned by tools, and excluded from Git.

Each campaign is content-hashed to block duplicates. Generated, dry-run, and definite failure records remain retryable; published, scheduled, in-progress, and uncertain outcomes reserve that content. A SQLite write transaction reserves content and the daily slot before a Facebook request, preventing concurrent duplicate publishing. At most one immediate publish or unresolved in-flight attempt is allowed per Asia/Colombo calendar day. Published timestamps retain the Colombo offset; created and activity timestamps remain UTC. Scheduled posts are separately recorded.

## Tools

| MCP tool | Purpose |
|---|---|
| `get_server_status` | Safe configuration and gate status |
| `verify_facebook_connection` | Confirm the configured Page is reachable |
| `validate_facebook_token` | Inspect token validity, expiry, and scopes |
| `retrieve_facebook_posts` | Read recent Page posts |
| `generate_promotional_content` | Sinhala/English promotional copy |
| `generate_advertisement` | Branded 1080×1080 PNG from one of three templates |
| `publish_facebook_post` | Text or image post; dry-run unless both gates permit |
| `schedule_facebook_post` | ISO-8601 scheduled post; same gates apply |
| `daily_activity_report` | Read/save daily campaign and activity history |
| `diagnose_publish_reservation` | Read-only runtime fingerprint, duplicate reservation, and Colombo daily-slot diagnostics |

## Setup

`diagnose_publish_reservation` reports loaded module paths and code fingerprint plus read-only reservation and daily-slot decisions for a supplied caption and image.

The existing environment uses the official MCP Python SDK's `mcp.server.fastmcp.FastMCP` implementation.

1. Activate `.venv` and verify dependencies: `.\.venv\Scripts\python.exe -m pip check`.
2. Keep the existing `.env`. Never commit it. Compare variable names with `.env.example` without replacing credentials.
3. Ensure the Page token has only the required Page permissions (typically `pages_show_list`, `pages_read_engagement`, and `pages_manage_posts`).
4. Customize colors and business details in `brand.md`.
5. Run tests: `.\.venv\Scripts\python.exe -m pytest -q`.
6. Start manually: `.\.venv\Scripts\python.exe -m facebook_mcp.server`.

## Codex MCP configuration

Project-local `.codex/config.toml` defines `mali-facebook-marketing` using the existing virtual environment and working directory. The user-level Codex configuration may also define the same server; keep both blocks aligned if both are used. Restart Codex after changing either file so it reloads MCP configuration. Verify the connection by listing all nine MCP tools and calling `get_server_status`; it must show `publishing_enabled: false` and `can_publish: false`. `verify_facebook_connection` performs a read-only Page request.

If your Codex installation only reads the user-level configuration, copy the `[mcp_servers.mali-facebook-marketing]` block into the user Codex `config.toml`, preserving the absolute paths shown in the project file.

## Daily Codex automation

Create a daily Codex automation with a prompt like:

> Call the Mali Facebook Marketing MCP. Check server status and stop unless publishing is disabled. Generate today's bilingual campaign concept and branded advertisement, record a dry-run post, then save and summarize today's activity report. Do not enable publishing and do not create paid ads.

Choose a local run time in Codex Automations. While approval is pending, the automation should generate and record previews only. After reviewing output, production publishing still requires an explicit manual `.env` change to both safety gates; do not put credentials or gate changes in the automation prompt.

## Production approval checklist

Before the owner explicitly approves production: validate the token, verify Page identity, review permissions, back up the SQLite database, inspect a generated preview, confirm timezone expectations, and run the complete tests. Then change `ENABLE_PUBLISHING=true` and `DRY_RUN=false` manually. Revert either gate to its safe value to stop publishing.

## Data locations

- SQLite history: `data/campaigns.sqlite3`
- Generated artwork: `generated_ads/`
- Saved reports: `reports/`

All are ignored by Git. Facebook API errors are sanitized so request failures do not include token values.
"# facebook-mcp" 

## Verified Facebook post links

Image uploads return a photo `id` and a separate `post_id`. Publishing now records the latter and retrieves `permalink_url` through a read-only Graph API lookup. Campaign reports expose the stored API permalink; never construct a Facebook URL from an ID. A missing permalink must be reported as unavailable, not guessed. Metadata lookup failure does not reverse publication or permit retry. Restart Codex to load these MCP code changes.
