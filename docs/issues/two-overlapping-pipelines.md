# Two overlapping pipelines, only the old one runs

**Severity:** high, it's the main thing making changes expensive

- **Old, in production:** `src/p3news/__main__.py`. One function of about 150 lines (`main`, from line 61) downloads, parses, caches, sorts, builds the feed, talks to Mastodon and decides what to post. Most of it can't be tested without the network, and two blocks carry `# TODO refactor`.
- **New, unfinished:** `src/p3news/cli.py` and `src/p3news/scrapers/`, based on Crawlee. `build` ends with `# TODO` (`cli.py:82`) and writes no output. Nothing in `pyproject.toml` or the workflow runs it, and its code hasn't changed since October 2025.

praha3, zdopravy and novatrojka are implemented in both, and there are two different `Article` models. The copies have already drifted: a bug with the `seznam` tag is fixed only in the new one (see `zdopravy-seznam-tag.md`), while "dnes" as a date is handled only in the old one. Crawlee is a production dependency that production never uses.

## Fix

Decide on one. Either way, the target is the same: one `Article` model, one module per source with a pure `parse(content) -> list[Article]`, and thin I/O around it.

Suggestion: keep plain httpx and drop Crawlee. The sources are a few pages, feeds and JSON endpoints fetched once a day, which doesn't need a crawling framework. Move the parsing logic worth keeping over from `scrapers/`.
