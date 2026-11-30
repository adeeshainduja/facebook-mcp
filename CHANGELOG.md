# Changelog

## Unreleased

- Fixed daily publishing limits and default daily reports to use the Asia/Colombo calendar day; published timestamps retain the local offset.
- Fixed duplicate detection so generated, dry-run, and definite failed campaigns can be retried, while published, scheduled, in-progress, and uncertain posts remain reserved.
- Added atomic SQLite publish claims to prevent concurrent duplicate posts and concurrent daily-slot use; transport failures are recorded as uncertain.
- Added a credential-free, read-only MCP diagnostic for loaded runtime code, module paths, database state, duplicate reservations, and the Colombo daily slot; unified preview and live duplicate lookups.
- Corrected user-level Windows MCP command and working-directory paths to TOML literal strings.
- Added STDIO JSON-RPC handshake and tool discovery coverage.

## 1.0.0 - 2026-11-30

- Added FastMCP server with Facebook Graph API v27.0 connectivity, token validation, Page post retrieval, publishing, and scheduling.
- Added independent publishing and dry-run safety gates.
- Added SQLite campaign history, normalized duplicate detection, UTC daily publishing limit, and daily reports.
- Added deterministic Sinhala/English promotional content generation.
- Added configurable 1080×1080 `modern`, `minimal`, and `bold` Pillow templates driven by `brand.md`.
- Added unit, integration, black-box, and white-box tests with mocked publishing calls.
- Added project-local Codex MCP configuration and automation guidance.
