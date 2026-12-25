# P3news 📰

Prague 3 news aggregator. Outputs of this program:

- [Mastodon bot](https://mastodonczech.cz/@p3news)
- [Atom feed](https://honzajavorek.github.io/p3news/p3news.xml)

This is Honza Javorek's hobby project. No warranty, no SLAs.

## Development

The project uses [uv](https://docs.astral.sh/uv/).

- `uv run p3news build` fetches articles and writes the feed to `site/p3news.xml`. It never posts anything.
- `uv run p3news post` **publicly posts** the oldest article which isn't on Mastodon yet. It reads what `build` saved to `articles.json` and needs `MASTODON_ACCESS_TOKEN`.
- `uv run pytest`, `uv run ruff check` and `uv run ruff format` test, lint and format the code.

Each source is a module in `src/p3news/sources/` with `URLS` to download, `MAX_AGE` of articles to publish (or `None`), `HAS_DATES`, and a `parse()` function, registered in `SOURCES`. Set `MAX_AGE` if the source lists articles going years back, otherwise the bot would post them all, from the oldest. If the source doesn't say when its articles were published, set `HAS_DATES` to `False` and `build` dates them by the day they first appeared in the published feed.

GitHub Actions run both commands daily. A push to `main` only rebuilds the feed.
