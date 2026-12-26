import logging
import re
from datetime import date, datetime, timedelta
from urllib.parse import urljoin

from bs4 import Tag

from p3news.models import Article
from p3news.sources.dates import prague_midnight
from p3news.sources.html import select_items


logger = logging.getLogger(__name__)

BASE_URL = "https://prazska.drbna.cz/"

URLS = [f"{BASE_URL}z-kraje/praha-3.html"]

MAX_AGE = timedelta(days=30)

DROP = [
    '//*[@id="hodnoceni"]',
    '//a[contains(@class, "inline-rel")]',
    '//div[contains(@class, "poll")]',
]


def parse(content: bytes, today: date) -> list[Article]:
    articles = []
    for item in select_items(content, ".article-col .shero"):
        date_text = item.select(".byline span")[-1].text.strip()
        # Fresh articles only have e.g. 'před 4 h', they get a date the next day
        if re.fullmatch(r"před \d+\xa0h", date_text):
            logger.info(f"Leaving for later, published {date_text}: {item.h3.text}")
        else:
            articles.append(parse_article(item, date_text))
    return articles


def parse_article(item: Tag, date_text: str) -> Article:
    return Article(
        title=item.h3.text.strip(),
        lead=item.p.text.strip(),
        image_url=urljoin(BASE_URL, item.img["src"]),
        url=urljoin(BASE_URL, item.a["href"]),
        tags=[item.select_one(".badge").text.strip()],
        published_at=prague_midnight(datetime.strptime(date_text, "%d. %m. %Y").date()),
    )
