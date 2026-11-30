# Agent Operating Instructions

## Non-negotiable safety rules

- Never display, copy, overwrite, commit, or log `.env` credentials.
- Keep `ENABLE_PUBLISHING=false` until the project owner explicitly approves production publishing.
- Do not create paid advertisements or interact with Facebook Ads Manager.
- All test publishing calls must be mocked. Never use a real Facebook token in tests.
- Before any publishing workflow, call `get_server_status`; treat `can_publish=false` as an intentional safety state.
- Preserve duplicate protection and the one-successful-publication-per-UTC-day rule.

## Development workflow

Use the existing `.venv`. Run `.\.venv\Scripts\python.exe -m pytest -q` after changes. Graph API endpoints must remain pinned to v27.0 unless an explicit migration is requested. New tools must return structured, credential-free values and record meaningful activity in SQLite. Update README, CHANGELOG, and TEST_REPORT when behavior changes.

## Automation workflow

Daily Codex automation may generate copy, artwork, dry-run campaigns, and reports. It must not change environment gates. Treat a dry-run result as success only for preview generation, never as proof that Facebook published content.
