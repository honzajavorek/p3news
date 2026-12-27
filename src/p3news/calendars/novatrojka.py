import logging
import re
from datetime import date, time

from bs4 import Tag

from p3news.events import Event
from p3news.sources.html import select_items


logger = logging.getLogger(__name__)

NAME = "Nová Trojka"

VENUES = ["Nová Trojka"]

WEEKDAYS = ["pondělí", "úterý", "středa", "čtvrtek", "pátek", "sobota", "neděle"]

DAY = r"(\w+) (\d+)\. ?(\d+)\."


def get_urls(first_day: date, last_day: date) -> list[str]:
    return ["https://www.nova-trojka.cz/index.php/akce/"]


def select(content: bytes) -> list[Tag]:
    return select_items(content, "article.post", "events")


def parse(item: Tag, today: date) -> Event:
    link = item.select_one(".entry-title a")
    lines = [
        " ".join(line.split())
        for line in item.select_one(".entry-content").stripped_strings
    ]
    if len(lines) != 2:
        raise ValueError(f"Expected a date and a time, got {lines}")
    starts_on, ends_on = parse_dates(lines[0], today)
    starts_at, ends_at = parse_times(lines[1])
    return Event(
        title=link.text.strip(),
        url=link["href"],
        starts_on=starts_on,
        ends_on=ends_on,
        starts_at=starts_at,
        ends_at=ends_at,
        source_name=NAME,
    )


def parse_dates(text: str, today: date) -> tuple[date, date]:
    match = re.fullmatch(rf"{DAY}(?: – {DAY})? (\d{{4}})", text)
    if not match:
        raise ValueError(f"Unexpected date: {text}")
    *start, end_weekday, end_day, end_month, year = match.groups()
    end = [end_weekday, end_day, end_month] if end_weekday else start
    # In January they sometimes write the previous year by mistake
    for end_year in (int(year), int(year) + 1):
        start_year = end_year - 1 if int(start[2]) > int(end[2]) else end_year
        dates = (
            date(start_year, int(start[2]), int(start[1])),
            date(end_year, int(end[2]), int(end[1])),
        )
        if [WEEKDAYS[day.weekday()] for day in dates] == [start[0], end[0]]:
            if end_year != int(year):
                logger.warning(f"Correcting the year to {end_year}: {text}")
            return dates
        if dates[1] >= today:
            break
    raise ValueError(f"Days of the week don't fit: {text}")


def parse_times(text: str) -> tuple[time, time]:
    match = re.fullmatch(r"(\d+)\.(\d+)-(\d+)\.(\d+)", text)
    if not match:
        raise ValueError(f"Unexpected time: {text}")
    hour, minute, end_hour, end_minute = map(int, match.groups())
    return time(hour, minute), time(end_hour, end_minute)
