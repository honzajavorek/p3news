import re
from datetime import date, timedelta

from bs4 import Tag

from p3news.models import Article
from p3news.sources.dates import prague_midnight
from p3news.sources.html import select_items


URLS = ["https://mestemnakole.cz/tag/praha-3/"]

MAX_AGE = timedelta(days=30)

DROP = ['//div[contains(@class, "donation")]']

MONTHS = {
    "ledna": 1,
    "února": 2,
    "března": 3,
    "dubna": 4,
    "května": 5,
    "června": 6,
    "července": 7,
    "srpna": 8,
    "září": 9,
    "října": 10,
    "listopadu": 11,
    "prosince": 12,
}


def parse(content: bytes, today: date) -> list[Article]:
    return [parse_article(item) for item in select_items(content, ".list .item")]


def parse_article(item: Tag) -> Article:
    link = item.select_one(".title a")
    image = item.select_one("img")
    return Article(
        title=link.text.strip(),
        lead=item.select_one(".excerpt").text.strip(),
        image_url=image["src"] if image else None,
        url=link["href"],
        tags=[category.text.strip() for category in item.select(".cats a")],
        published_at=prague_midnight(parse_date(item.select_one(".date").text.strip())),
    )


def parse_date(text: str) -> date:
    match = re.match(r"(\d{1,2})\. (\w+)\. (\d{4}),", text)
    if not match:
        raise ValueError(f"Unexpected date: {text}")
    day, month, year = match.groups()
    return date(int(year), MONTHS[month], int(day))
