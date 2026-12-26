from datetime import date

from p3news.models import Article
from p3news.sources.rss import parse_entries, parse_published_at


URLS = ["https://zdopravy.cz/feed/"]

MAX_AGE = None

DROP = [
    '//blockquote[contains(@class, "wp-embedded-content")]',
    '//a[contains(@href, "?comments=")]',
]

REQUIRED_TAG = "Praha 3"

INTERNAL_TAG = "seznam"


def parse(content: bytes, today: date) -> list[Article]:
    articles = [
        Article(
            title=entry.title,
            lead=entry.summary.strip(),
            url=entry.link,
            tags=[tag.term for tag in entry.tags if tag.term != INTERNAL_TAG],
            published_at=parse_published_at(entry),
        )
        for entry in parse_entries(content)
    ]
    return [article for article in articles if REQUIRED_TAG in article.tags]
