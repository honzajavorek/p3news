# The feed is oldest first and every entry looks updated daily

**Severity:** medium, affects feed subscribers

Both checked on the published feed on 2026-12-25:

- **Order.** Articles are sorted newest first (`src/p3news/__main__.py:141`), but feedgen's `add_entry()` prepends by default, which reverses them. The oldest article ends up on top.
- **Updated dates.** The code never sets `entry.updated()`, so feedgen fills in the current time. All 21 entries claim to have been updated that day, and will again after the next run. Readers that follow `<updated>` may show old articles as changed.

The README also calls the output an RSS feed, while it's Atom (`feed.atom_str()`).

## Fix

Use `add_entry(order="append")` and `entry.updated(article.published_at)`. Move feed generation to a pure function (articles → bytes) and test the order and the dates.
