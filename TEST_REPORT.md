# Test Report

## Scope

The suite covers content generation, branding, all image templates, SQLite history, publishing state transitions, duplicate detection, concurrent publish reservations, Colombo daily limits, publishing gates, public behavior, Graph request construction, scheduling, and mocked enabled-mode publishing. No test performs a real Facebook publishing call.

Targeted regressions also verify the read-only runtime diagnostic reports module paths, loaded-code fingerprint, database reservation state, and daily-slot state without mutating SQLite.

## Test classes

- Unit: pure content, database state classification and concurrency, brand parsing, and 1080×1080 design behavior.
- Integration: Facebook client/session interaction, dry-run-to-live retry, definite failure retries, uncertain outcomes, duplicate blocking, and enabled publishing/scheduling with mocks.
- Black-box: public service status and input rejection.
- White-box: internal dry-run, hashing, and duplicate safeguards.

## Latest result

Executed on 2026-11-30 with the existing Python 3.14 virtual environment after the duplicate-state, atomic-claim, and runtime-diagnostic changes:

```text
34 passed
```

The SQLite history inspection found one record for the affected advertisement, in `dry_run` state, with no scheduled time or publication timestamp. Dry-run rows no longer reserve duplicate content. No Facebook publishing call was made during this fix; enabled-mode coverage uses mocked clients only.

The new diagnostic is covered locally. The current connected MCP tool manifest predates that addition; reload Codex to expose it and inspect its live-process fingerprint.

## External verification not performed

Live Facebook connectivity and token permission verification require the configured network and Page credentials. These checks are intentionally not run as part of development because they could access the production Page. Use the read-only MCP tools after reviewing configuration.

## 2026-11-30 — Post ID/permalink regression run

`python -m pytest -q`: **36 passed, 1 failed**. Three new mocked regressions passed: photo/post ID distinction with persisted API permalink, metadata failure preserving publication/duplicate protection, and photo-only responses retaining an uncertain reservation. The unrelated existing `test_brand_parser` expects `Mali Creation`, while brand.md now specifies `MALI CREATION`; brand data and that test were left unchanged. All publishing tests used mocks. Production checks were GET-only; no post was created or deleted.
