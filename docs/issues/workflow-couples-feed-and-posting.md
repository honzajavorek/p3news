# Feed and Mastodon depend on each other, and every push can post

**Severity:** medium

- **A Mastodon failure blocks the feed.** `p3news` writes the feed and then posts, in one command. If Mastodon is down, the step fails and the finished feed is never deployed (`.github/workflows/scrape.yml`).
- **One source blocks everything.** If praha3.cz is down, articles from Zdopravy.cz aren't published either. On 2026-11-08 the run failed on a 502 from praha3.cz. Failing loudly is right, but it doesn't have to stop the other sources.
- **Every push to `main` can post.** The workflow runs on push, so merging a dependency update or editing docs publishes another article if one is waiting, on top of the daily one. The program also has no explicit way to run without posting.

## Fix

- Split the command in two: build the feed, and post. Deploy the feed even if posting fails, and still mark the run as failed.
- Collect errors per source, publish the rest, then exit with an error.
- Post only on `schedule` and `workflow_dispatch`, or at least ignore docs with `paths-ignore`.
