# The "seznam" tag from Zdopravy.cz leaks into the feed and posts

**Severity:** low

`src/p3news/__main__.py:126` filters tags with `if tag not in ["seznam"]`, but `tag` is a feedparser object, not a string, so the condition is always true. On 2026-12-25, 99 of the 100 entries in the source feed had this tag, and it's in the published feed as a category. The code turns it into a `#seznam` hashtag the same way.

Articles from this source are also tagged "Praha 3", which becomes `#praha3`, and line 216 then appends another `#praha3`.

## Fix

Compare `tag.term`, as `src/p3news/scrapers/zdopravy.py:17` does, and remove duplicate hashtags. Cover both with a test.
