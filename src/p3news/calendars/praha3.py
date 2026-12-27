import re
from datetime import date, time, timedelta
from urllib.parse import urljoin

from bs4 import Tag

from p3news.events import Event
from p3news.sources.html import select_items


BASE_URL = "https://www.praha3.cz/"

NAME = "Praha 3"

VENUES = []

# Disallowed by robots.txt, but the town hall allowed it, see
# docs/superpowers/specs/2026-12-27-calendar-design.md
WEEK_URL = (
    f"{BASE_URL}ajax/uniModule:yes/_mod:CalendarEvents"
    "/_handler:CalendarEventsAjax/case:weekSnippet"
    "?template=Modules/CalendarEvents/calendarEventsList.tpl"
    "&name=calendarSnippet&date="
)


def get_urls(first_day: date, last_day: date) -> list[str]:
    monday = first_day - timedelta(days=first_day.weekday())
    weeks_count = (last_day - monday).days // 7 + 1
    return [f"{WEEK_URL}{monday + timedelta(weeks=n)}" for n in range(weeks_count)]


def select(content: bytes) -> list[Tag]:
    days = select_items(content, ".calendar-item", "events")
    # Days without events have just a label and a date. Taking everything else
    # makes changes of the markup fail instead of looking like an empty week.
    events = ":scope > :not(.item-label, .item-date) > *"
    return [item for day in days for item in day.select(events)]


def parse(item: Tag, today: date) -> Event:
    link = item.select_one(".event-label a")
    starts_on = parse_date(item.find_parent(class_="calendar-item"))
    starts_at, ends_at = parse_times(get_text(item.select_one(".event-time")))
    place = get_text(item.select_one(".event-info"))
    return Event(
        title=get_text(link),
        url=urljoin(BASE_URL, link["href"]),
        starts_on=starts_on,
        ends_on=starts_on + timedelta(days=1) if ends_at < starts_at else starts_on,
        starts_at=starts_at,
        ends_at=ends_at,
        place=None if place == "-" else place,
        source_name=NAME,
    )


def parse_date(day: Tag) -> date:
    """Get the date from the position in the week, only the week has a year"""
    calendar = day.find_parent(class_="calendar")
    heading = get_text(calendar.select_one(".calendar-header-actual"))
    match = re.fullmatch(r"(\d+)\. týden (\d{4})", heading)
    if not match:
        raise ValueError(f"Unexpected week: {heading}")
    week, year = map(int, match.groups())
    position = [d is day for d in calendar.select(".calendar-item")].index(True)
    result = date.fromisocalendar(year, week, position + 1)
    text = get_text(day.select_one(".item-date"))
    if text != f"{result.day}. {result.month}.":
        raise ValueError(f"Expected {result}, got {text}")
    return result


def parse_times(text: str) -> tuple[time, time]:
    match = re.fullmatch(r"(\d+):(\d+) - (\d+):(\d+)", text)
    if not match:
        raise ValueError(f"Unexpected time: {text}")
    hour, minute, end_hour, end_minute = map(int, match.groups())
    return time(hour, minute), time(end_hour, end_minute)


def get_text(element: Tag) -> str:
    return " ".join(element.get_text().split())
