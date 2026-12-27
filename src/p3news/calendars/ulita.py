import logging
from datetime import date, datetime
from urllib.parse import urljoin

from bs4 import Tag

from p3news.events import Event
from p3news.sources.html import select_items


logger = logging.getLogger(__name__)

BASE_URL = "https://www.ulita.cz/"

NAME = "Ulita"

VENUES = ["Komunitní centrum Hasičárna", "DDM Praha 3 Ulita"]


def get_urls(first_day: date, last_day: date) -> list[str]:
    return [f"{BASE_URL}akce"]


def select(content: bytes) -> list[Tag]:
    return select_items(content, ".card:has(.card-title)", "events")


def parse(item: Tag, today: date) -> Event | None:
    link = item.select_one(".card-title a")
    title = link.text.strip()
    dates = item.select_one("p:has(.fa-calendar-alt)").text.strip()
    if dates == "Termín neuveden":
        logger.info(f"Skipping event without a date: {title}")
        return None
    starts_on, ends_on = map(parse_date, dates.split(" – "))
    return Event(
        title=title,
        url=urljoin(BASE_URL, link["href"]),
        starts_on=starts_on,
        ends_on=ends_on,
        place=item.select_one("p:has(.fa-map-marker-alt)").text.strip(),
        source_name=NAME,
    )


def parse_date(text: str) -> date:
    return datetime.strptime(text, "%d.%m.%Y").date()
