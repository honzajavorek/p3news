# Bot reposts old articles because it only sees its last 40 posts

**Severity:** high, blocks turning Nová Trojka back on

`src/p3news/__main__.py:187` calls `client.account_statuses(account_id, limit=100)` to find out what was already posted. Mastodon caps `limit` at 40 for this endpoint and silently returns 40. An article that stays in its source longer than 40 posts gets posted again.

This is the cause of the "it's buggy, repeats over time" TODO at `src/p3news/__main__.py:93`, for which Nová Trojka is commented out. Checked on 2026-12-25 against all 631 posts of the bot: three Nová Trojka URLs were reposted, six times in total, and each time exactly 41 posts after the previous one. No other source has repeated so far.

## Fix

- Page through older statuses (e.g. `client.fetch_next()`) until they are older than the oldest article being considered for posting, or through all of them.
- Extract the choice of what to post into a pure function (articles + posted URLs → articles to post) and test it.
- Then turn Nová Trojka back on and delete the commented-out block.
