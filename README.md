# P3news 📰

Prague 3 news aggregator. Outputs of this program:

- [Website](https://honzajavorek.github.io/p3news/)
- [Mastodon bot](https://mastodonczech.cz/@p3news)
- [Atom feed](https://honzajavorek.github.io/p3news/p3news.xml)

This is Honza Javorek's hobby project. No warranty, no SLAs.

## Development

The project uses [uv](https://docs.astral.sh/uv/).

- `uv run p3news build` fetches articles and writes the feed to `site/p3news.xml` and the website with their full texts to `site/`. Pages of the website tell search engines not to index them. It never posts anything. If there's a photo of the author of an opinion piece in `src/p3news/photos/`, it replaces the article's picture with the photo in a circle, on a green background with stripes for the opposition and without them for the coalition, and saves that to `site/images/`. The name of the original picture says which one it is, and with an unknown name the article is left out and the build fails at the end. Pages of articles have their own copies of pictures, WebP at most 800 px wide, saved next to the pages. The feed and Mastodon use the original ones. An article whose picture can't be downloaded or read is left out and the build fails at the end.
- `uv run p3news post` **publicly posts** the oldest article which isn't on Mastodon yet. It reads what `build` saved to `articles.json` and needs `MASTODON_ACCESS_TOKEN`.
- `uv run --group photos python scripts/update_photos.py` downloads photos of elected members of the council from [programydovoleb.cz](https://programydovoleb.cz/), crops them around the faces and saves them to `src/p3news/photos/`. It overwrites photos, but never deletes any, so photos from elsewhere stay unless the site gets one of the same person. Check the changed photos before committing them.
- `uv run pytest`, `uv run ruff check` and `uv run ruff format` test, lint and format the code.
- `npm ci` installs [stylelint](https://stylelint.io/) and `npm run lint` lints the CSS. Node.js is only for linting, the website builds without it. The rules in `.stylelintrc.json` are strict on purpose and can't be disabled from the CSS.
- `.githooks/pre-commit` lints the CSS being committed. To enable it in a new clone, run `git config core.hooksPath .githooks`, unless you already have hooks which call it.

The website must always be:

- **Mobile-first.** The layout for phones is the default one, anything for larger screens only adds to it.
- **Very lean and efficient.** Pages stay small and fast, and everything added to them has to be worth its weight.
- **Progressively enhanced.** Everything can be read and used with just HTML. CSS, and JavaScript if there ever is any, only make it better.

The design of the website is a single handwritten file, `src/p3news/static/style.css`, which `build` copies to `site/`. It's one column for phones, larger screens only get margins.

Each source is a module in `src/p3news/sources/` with a `NAME` and `MAX_AGE` of articles to publish (or `None`), registered in `SOURCES` under a unique slug. Pages of its articles are at `a/<slug>/` on the website. Set `MAX_AGE` if the source lists articles going years back, otherwise the bot would post them all, from the oldest.

Sources with separate article pages provide `URLS` to download, `DROP` with XPaths of elements to leave out of texts of articles, and a `parse()` function. `parse()` sets `lead` only if the text of the article doesn't start with it, otherwise the first paragraph becomes the lead. It sets `author_in_lead` for opinion pieces whose lead only introduces the author, their titles then get published as "Name Surname: Title".

The [Praha 3 noticeboard on Munipolis](https://praha3.munipolis.cz/) is [temporarily disabled](docs/issues/munipolis.md) because it blocks GitHub Actions runner IPs. Its timeline supplies the full text of each article. `fetch()` gets a fresh guest token and requests the latest 50 active news posts. A post with an unexpected account, type, URL or image record causes the build to report a source failure. The build keeps the last 30 days, using publication times in Prague. `extract()` cleans the HTML, removes the greeting and capitalizes the first letter that follows. Links in the lead stay clickable on the article page.

Praha 3 opinion bylines can include a role after the party in parentheses. The parser accepts coalition and opposition representatives, `radní`, `starosta`, `starostka`, `místostarosta` and `místostarostka`. It also accepts the specific titles used for culture, education, urban development and sport, and social affairs and health. An unfamiliar byline causes the build to report the article as failed.

Calendars of events are modules in `src/p3news/calendars/`, registered in `CALENDARS`. Their events which start today or in the next 30 days are only on the website, not in the feed or on Mastodon. Institutions with their own calendar are listed in its `VENUES` the way Praha 3 calls them, and their events in the calendar of Praha 3 are ignored. Events which a calendar lists twice are there just once.

GitHub Actions run both commands daily. A push to `main` only rebuilds the feed and the website.

Failed requests to websites and failed network connections or server errors of Mastodon are retried up to three times, with growing waits. All requests share the policy in `src/p3news/web.py`. Posts have an idempotency key, so a retry never publishes an article twice.
