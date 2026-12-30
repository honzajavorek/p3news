# Munipolis news
**Status:** In progress

See [spec](../specs/2026-12-30-munipolis.md). One review group covers the source and build together, followed by final integration review.

## Task 1. Add the public news source and integrate the build
**Implementer:** standard (guest API, article HTML and shared build integration)

- [ ] Write failing tests for the public guest request and filtered timeline, article mapping, Prague timestamps, meaningful leads, safe body HTML, missing images, age cutoff, failures and build outputs. Use small offline fixtures.
- [ ] Implement src/p3news/sources/munipolis.py and register munipolis in SOURCES. Keep HTTP separate from pure transforms. GET /mr-api-token on the noticeboard and POST the public timeline query with the guest bearer scoped to that request. Use the latest 50 active news posts for account 2484. Verify account, type and original URLs. Use existing HTML cleaning and image handling. Adapt src/p3news/cli.py to consume inline content without downloading detail pages. Preserve other sources and serialized output contracts.
- [ ] Document in README.md and retire the stale Munipolis note in docs/issues/more-sources.md. Run pytest, Ruff and CSS lint, then commit.
- [ ] Verify a live source build without posting and review the group and integration before pushing code.
