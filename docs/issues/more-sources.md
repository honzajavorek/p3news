# Sources that could be added

An unfinished rewrite had scrapers for three more sources. They never ran in production and were removed on 2026-12-25 (last present in commit `7df134c`). State of the sources on that day:

- **bezpecnost.praha.eu** (fires, accidents, burst pipes): works. The endpoint returns JSON where events have `administrativeDistrict`, 5 of 92 events in a month were in Praha 3. Before adding it, decide whether the bot should post incidents at all: it posts one article a day, with a delay, and most of the events are over within hours.
- **praha3.munipolis.cz**: the page no longer contains `mrApiToken`, which the scraper used to call `api.munipolis.com/api/timeline`. Needs a new way in.
- **expats.cz**: the tags `prague-3` and `zizkov` now redirect to the general topic "Prague Life", so there's nothing to tell Praha 3 articles by.
