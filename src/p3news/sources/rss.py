from datetime import UTC, datetime

import feedparser


def parse_entries(content: bytes) -> list[feedparser.FeedParserDict]:
    entries = feedparser.parse(content).entries
    if not entries:
        raise ValueError("No articles in the feed")
    return entries


def parse_published_at(entry: feedparser.FeedParserDict) -> datetime:
    return datetime(*entry.published_parsed[:6], tzinfo=UTC)
