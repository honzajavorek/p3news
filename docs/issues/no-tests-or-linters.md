# No tests, no linters

**Severity:** high

There isn't a single test. pytest and ruff are commented out in `pyproject.toml`, in a config copied from another project (it measures coverage of `fiobank`). The only workflow is the production run itself, which doesn't run on pull requests, so Dependabot PRs are merged without any check. A new version of a dependency is first tried by the bot in production.

## Fix

- Turn on ruff and pytest, remove the leftovers of the copied config.
- Start with what's separate already: `parse_page()` and `parse_article()`, on saved HTML from praha3.cz. Add the rest as it gets extracted (see `two-overlapping-pipelines.md`).
- Add a workflow that runs both on pull requests.
