from datetime import date

from bs4 import BeautifulSoup

from p3news.models import Article
from p3news.sources.rss import parse_entries, parse_published_at


URLS = ["https://www.nova-trojka.cz/index.php/feed/"]

MAX_AGE = None

HAS_DATES = True


def parse(content: bytes, today: date) -> list[Article]:
    return [
        Article(
            title=entry.title,
            lead=parse_lead(entry.content[0]["value"]),
            url=entry.link,
            tags=["Nová Trojka", "rodina"],
            published_at=parse_published_at(entry),
        )
        for entry in parse_entries(content)
    ]


def parse_lead(html: str) -> str:
    paragraphs = BeautifulSoup(html, "html.parser").select("p")
    texts = (paragraph.get_text(" ", strip=True) for paragraph in paragraphs)
    return next(text for text in texts if text)
