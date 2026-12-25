from datetime import date, datetime, time
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup, Tag

from p3news.models import Article


BASE_URL = "https://www.praha3.cz/"

URLS = [f"{BASE_URL}aktualne-z-trojky/zpravy/page:{n}/" for n in range(1, 6)]


def parse(content: bytes, today: date) -> list[Article]:
    items = BeautifulSoup(content, "html.parser").select(".news-list-item")
    if not items:
        raise ValueError("No articles on the page")
    return [parse_article(item, today) for item in items]


def parse_article(item: Tag, today: date) -> Article:
    image = item.select_one(".item-image img")
    return Article(
        title=item.select_one(".item-text h3").text.strip(),
        lead=item.select_one(".item-text p").text.strip(),
        image_url=urljoin(BASE_URL, image.get("data-lazyload", image.get("src"))),
        url=urljoin(BASE_URL, item.select_one(".item-link")["href"]),
        tags=[tag.text.strip() for tag in item.select(".item-tags .tag")],
        published_at=datetime.combine(
            parse_date(item.select_one(".date").text.strip(), today),
            time(),
            tzinfo=ZoneInfo("Europe/Prague"),
        ),
    )


def parse_date(text: str, today: date) -> date:
    if text.lower() == "dnes":
        return today
    return datetime.strptime(text, "%d. %m. %Y").date()
