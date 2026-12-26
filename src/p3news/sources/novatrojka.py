from datetime import date

from p3news.models import Article
from p3news.sources.rss import parse_entries, parse_published_at


NAME = "Nová Trojka"

URLS = ["https://www.nova-trojka.cz/index.php/feed/"]

MAX_AGE = None

DROP = []


def parse(content: bytes, today: date) -> list[Article]:
    return [
        Article(
            title=entry.title,
            url=entry.link,
            tags=["Nová Trojka", "rodina"],
            published_at=parse_published_at(entry),
        )
        for entry in parse_entries(content)
    ]
