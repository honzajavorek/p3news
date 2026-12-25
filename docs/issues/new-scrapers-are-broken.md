# Most of the unfinished Crawlee scrapers don't work

**Severity:** medium, none of this runs in production

Each scraper in `src/p3news/scrapers/` was run on 2026-12-25 with the locked dependencies:

| Scraper | Result |
| --- | --- |
| zdopravy | Works, but isn't in the default list in `cli.py:30` |
| praha3 | `ImportError` when creating `HttpxHttpClient`: needs the `crawlee[httpx]` extra. It also doesn't handle "dnes" as a date |
| novatrojka | Returns nothing: `context.http_response.read()` isn't awaited (line 17) |
| munipolis | Returns nothing: `mrApiToken` is no longer in the page's HTML (line 24) |
| bezpecnost | Returns nothing: parsing is commented out and the response is printed instead (lines 23–42). The endpoint does return usable JSON, 5 of its 92 events were in Praha 3 |
| expats | Returns articles unrelated to Praha 3: `/tag/prague-3` now redirects to the general topic "Prague Life" |

Problems they share:

- **Duplicates.** All scrapers write to Crawlee's default dataset, so `crawler.get_data()` also returns what earlier scrapers stored. `scrape -s expats -s zdopravy` gave 37 items, only 19 of them unique.
- **Failures look like success.** When every request fails, the scraper logs the error, returns `[]` and exits with 0.
- **Unused arguments.** munipolis computes `date_from` and `date_to` and never uses them.

## Fix

Depends on `two-overlapping-pipelines.md`. Don't repair these one by one before that's decided.
