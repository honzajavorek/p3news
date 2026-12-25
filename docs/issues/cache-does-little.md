# The cache does little and hides data flow

**Severity:** low

- `.cache` isn't kept between workflow runs, so in production every run starts empty and downloads all images again (20 on 2026-12-25, 45 seconds of a run of about a minute). The feed only needs their size and type, and the bot posts at most one image per run.
- The Zdopravy.cz response is read from the cache but never stored in it (`src/p3news/__main__.py:118-123`), so the cached branch never runs.
- Images are passed between steps through the cache (lines 168 and 208) under a `cast()`. If an entry were missing, it would fail with an unrelated `AttributeError` on `None`.

## Fix

Pass downloaded data between steps as values. Put caching inside `download()`, or drop it. For the feed, a `HEAD` request may be enough, if praha3.cz answers it with the right headers (not checked).
