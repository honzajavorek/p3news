"""Shared by websites of Kultura 3, which all have the same template"""

import re
from datetime import date, time

from bs4 import Tag

from p3news.dates import WEEKDAYS
from p3news.events import Event
from p3news.sources.html import get_text, select_items


DAY = r"(\d+)\. (\d+)\. (\d{2})"


def select(content: bytes) -> list[Tag]:
    return select_items(content, "#filtered-performances .loop-item", "events")


def parse_event(item: Tag, source_name: str, today: date) -> Event:
    text = get_text(item.select_one(".date"))
    starts_on, ends_on, starts_at = parse_date_time(text, today)
    return Event(
        title=get_text(item.select_one(".title")),
        url=item.select_one("a.card-btn")["href"],
        starts_on=starts_on,
        ends_on=ends_on,
        starts_at=starts_at,
        source_name=source_name,
    )


def parse_date_time(text: str, today: date) -> tuple[date, date, time | None]:
    """Parse the first day, the last day and the time when an event starts"""
    if match := re.fullmatch(rf"{DAY} — {DAY}", text):
        starts_on = parse_day(*match.groups()[:3])
        ends_on = parse_day(*match.groups()[3:])
        if ends_on < starts_on:
            raise ValueError(f"Ends before it starts: {text}")
        return starts_on, ends_on, None
    match = re.fullmatch(
        r"(\w+) (\d+)\. (\d+)\.(?: (\d{2}))? ve? (\d+)(?:\.(\d{2})| h)", text
    )
    if not match:
        raise ValueError(f"Unexpected date: {text}")
    weekday, day, month, year, hour, minute = match.groups()
    if year:
        starts_on = parse_day(day, month, year)
    else:  # the websites leave out the current year
        starts_on = date(today.year, int(month), int(day))
    if WEEKDAYS[starts_on.weekday()] != weekday:
        raise ValueError(f"Day of the week doesn't fit: {text}")
    return starts_on, starts_on, time(int(hour), int(minute or 0))


def parse_day(day: str, month: str, year: str) -> date:
    return date(2000 + int(year), int(month), int(day))
