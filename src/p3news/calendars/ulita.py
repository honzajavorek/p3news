import logging
import re
from datetime import date, datetime
from urllib.parse import urljoin

from bs4 import Tag

from p3news.events import Event
from p3news.sources.html import get_text, select_items


logger = logging.getLogger(__name__)

BASE_URL = "https://www.ulita.cz/"

NAME = "Ulita"

VENUES = ["Komunitní centrum Hasičárna", "DDM Praha 3 Ulita"]

DAY = r"\d{2}\.\d{2}\.\d{4}"

TIME = r"\d{2}:\d{2}"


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


def parse_page(event: Event, content: bytes) -> list[Event]:
    """Split an event to its sessions, the list has only the first and last day"""
    selector = "li:has(> p > .fa-calendar-alt) > p:last-child"
    [dates] = select_items(content, selector, "dates")
    sessions = [parse_session(text) for text in get_text(dates).split(", ")]
    return [
        event.model_copy(
            update={
                "starts_on": start.date(),
                "ends_on": end.date(),
                "starts_at": start.time(),
                "ends_at": end.time(),
            }
        )
        for start, end in sessions
    ]


def parse_session(text: str) -> tuple[datetime, datetime]:
    match = re.fullmatch(rf"({DAY}) ({TIME}) – (?:({DAY}) )?({TIME})", text)
    if not match:
        raise ValueError(f"Unexpected date: {text}")
    start_day, start_time, end_day, end_time = match.groups()
    start = parse_datetime(start_day, start_time)
    end = parse_datetime(end_day or start_day, end_time)
    if end < start:
        raise ValueError(f"Ends before it starts: {text}")
    return start, end


def parse_datetime(day: str, day_time: str) -> datetime:
    return datetime.strptime(f"{day} {day_time}", "%d.%m.%Y %H:%M")
