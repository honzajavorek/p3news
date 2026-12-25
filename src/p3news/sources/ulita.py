from datetime import date
from urllib.parse import urljoin

from bs4 import Tag

from p3news.models import Article
from p3news.sources.dates import prague_midnight
from p3news.sources.html import select_items


URLS = ["https://www.ulita.cz/"]

MAX_AGE = None

HAS_DATES = False


def parse(content: bytes, today: date) -> list[Article]:
    items = select_items(content, ".card:has(a[href^='./hlavni-udalosti/'])")
    return [parse_article(item, today) for item in items]


def parse_article(item: Tag, today: date) -> Article:
    link = item.select_one(".card-title a")
    return Article(
        title=link.text.strip(),
        lead=item.p.get_text(" ", strip=True),
        image_url=item.img["src"],
        url=urljoin(URLS[0], link["href"]),
        tags=["Ulita", "děti"],
        published_at=prague_midnight(today),
    )
