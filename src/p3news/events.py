from collections.abc import Mapping, Sequence
from datetime import date, time

from pydantic import BaseModel
from slugify import slugify


# Slug of the calendar which lists events of the others as well
CITY = "praha3"


class Event(BaseModel):
    title: str
    url: str
    starts_on: date
    ends_on: date
    starts_at: time | None = None
    ends_at: time | None = None
    place: str | None = None
    source_name: str


def keep_upcoming(events: list[Event], first_day: date, last_day: date) -> list[Event]:
    return [
        event
        for event in events
        if event.ends_on >= first_day and event.starts_on <= last_day
    ]


def soonest_first(events: list[Event]) -> list[Event]:
    return sorted(
        events, key=lambda event: (event.starts_on, event.starts_at or time.min)
    )


def merge_calendars(
    events: Mapping[str, list[Event]], venues: Mapping[str, Sequence[str]]
) -> list[Event]:
    """Merge events of calendars, given by slugs, without duplicates"""
    city_events = events.get(CITY, [])
    merged = []
    for slug, calendar_events in events.items():
        if slug == CITY:
            merged += calendar_events
        else:
            merged += drop_duplicates(calendar_events, city_events, venues[slug])
    return merged


def drop_duplicates(
    events: list[Event], city_events: list[Event], venues: Sequence[str]
) -> list[Event]:
    """Leave out events of a venue which are in the calendar of the city as well"""
    return [
        event
        for event in events
        if not any(is_same(event, city_event, venues) for city_event in city_events)
    ]


def is_same(event: Event, city_event: Event, venues: Sequence[str]) -> bool:
    city_title, separator, venue = city_event.title.rpartition(" — ")
    if not separator or venue not in venues:
        return False
    if not event.starts_on <= city_event.starts_on <= event.ends_on:
        return False
    if event.starts_at and city_event.starts_at != event.starts_at:
        return False
    words = set(slugify(event.title).split("-"))
    city_words = set(slugify(city_title).split("-"))
    shared_count = len(words & city_words)
    return shared_count >= min(len(words), len(city_words)) / 2
