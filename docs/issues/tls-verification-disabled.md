# TLS certificates aren't verified

**Severity:** medium

`download()` in `src/p3news/__main__.py:233` sets `verify=False` for all sources, and so does `src/p3news/scrapers/praha3.py:13`. Whatever comes back is posted publicly under the bot's name, so a tampered response would be too.

There's no note on why it's off. On 2026-12-25, praha3.cz, zdopravy.cz and nova-trojka.cz all worked with verification on, using httpx on a Mac. It hasn't been tried on a GitHub Actions runner.

## Fix

Remove `verify=False`. If a source fails on the runner, turn verification off only for that one, with a comment pointing here.
