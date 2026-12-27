from datetime import date, datetime
from urllib.parse import urljoin

from bs4 import Tag

from p3news.models import Article
from p3news.sources.dates import prague_midnight
from p3news.sources.html import select_items


BASE_URL = "https://www.praha3.cz/"

NAME = "Praha 3"

URLS = [f"{BASE_URL}aktualne-z-trojky/zpravy/page:{n}/" for n in range(1, 6)]

MAX_AGE = None

# Tags aren't reliable, see docs/issues/opinion-pieces.md
OPINIONS_PATH = "/nazory-zastupitelu/"

DROP = ['//div[contains(@class, "detail-gallery")]']


def parse(content: bytes, today: date) -> list[Article]:
    items = select_items(content, ".news-list-item")
    return [parse_article(item, today) for item in items]


def parse_article(item: Tag, today: date) -> Article:
    image = item.select_one(".item-image img")
    url = urljoin(BASE_URL, item.select_one(".item-link")["href"])
    return Article(
        title=item.select_one(".item-text h3").text.strip(),
        image_url=urljoin(BASE_URL, image.get("data-lazyload", image.get("src"))),
        url=url,
        tags=[tag.text.strip() for tag in item.select(".item-tags .tag")],
        published_at=prague_midnight(
            parse_date(item.select_one(".date").text.strip(), today)
        ),
        author_in_lead=OPINIONS_PATH in url,
    )


def parse_date(text: str, today: date) -> date:
    if text.lower() == "dnes":
        return today
    return datetime.strptime(text, "%d. %m. %Y").date()
