# Sources that could be added

An unfinished rewrite had scrapers for three more sources. They never ran in production and were removed on 2026-12-25 (last present in commit `7df134c`). State of the sources on that day:

- **bezpecnost.praha.eu** (fires, accidents, burst pipes): works. The endpoint returns JSON where events have `administrativeDistrict`, 5 of 92 events in a month were in Praha 3. Before adding it, decide whether the bot should post incidents at all: it posts one article a day, with a delay, and most of the events are over within hours.
- **praha3.munipolis.cz**: the page no longer contains `mrApiToken`, which the scraper used to call `api.munipolis.com/api/timeline`. Needs a new way in.
- **expats.cz**: the tags `prague-3` and `zizkov` now redirect to the general topic "Prague Life", so there's nothing to tell Praha 3 articles by.

Added and removed again on 2026-12-25:

- **ulita.cz** (news on the homepage): works, but the site has no publication dates. Commit `50809b5` dated articles by the day they first appeared in the published feed. If the source failed in one run, that date got lost and the next run dated all its articles as new. Before adding it back, carry the articles of a failed source over from the previously published feed.

Disabled on 2026-12-27, but the code is still there:

- **nova-trojka.cz** (family centre): the scraper in `src/p3news/sources/novatrojka.py` works (it no longer parses leads, they come from the texts), to enable it, add it back to `SOURCES`. When trying to extract full texts of articles, one of its four articles ("Naše herna je uzavřena…") gave only the site's boilerplate.
