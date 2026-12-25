# First-seen dates get lost when a source fails

Sources with `HAS_DATES = False` (Ulita) date their articles by the day they first appeared in the published feed. The feed is the only memory: if such a source fails in one run, the feed is published without its articles, and the next successful run dates them all as new.

Nothing gets posted twice, because posting skips URLs which are already on Mastodon. Articles not posted yet move to the back of the queue, and feed readers see newer dates.

Possible fix: when a source fails, carry its articles over from the previously published feed.
