import logging
from collections.abc import Mapping
from datetime import date, time

from pydantic import BaseModel


logger = logging.getLogger(__name__)

# Slug of the calendar which lists events at venues of the others as well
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
    """Keep only events which start in the period"""
    return [event for event in events if first_day <= event.starts_on <= last_day]


def keep_unfinished(
    events: list[Event], first_day: date, last_day: date
) -> list[Event]:
    """Keep also events which have already started, but haven't ended yet"""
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
    events: Mapping[str, list[Event]], own_venues: set[str]
) -> list[Event]:
    """Merge events of calendars, given by slugs

    Events of the city at venues which have their own calendar are left out.
    """
    merged = []
    for slug, calendar_events in events.items():
        if slug == CITY:
            calendar_events = drop_venues(calendar_events, own_venues)
        merged += drop_repeated(calendar_events)
    return merged


def drop_venues(city_events: list[Event], venues: set[str]) -> list[Event]:
    """Leave out events whose titles end with any of the venues"""
    remaining = [event for event in city_events if get_venue(event) not in venues]
    skipped_count = len(city_events) - len(remaining)
    logger.info(f"Skipping {skipped_count} events at venues with their own calendar")
    return remaining


def get_venue(city_event: Event) -> str | None:
    _, separator, venue = city_event.title.rpartition(" — ")
    return venue if separator else None


def drop_repeated(events: list[Event]) -> list[Event]:
    """Leave out events which differ from a previous one only by the URL"""
    unique: list[Event] = []
    for event in events:
        if any(
            event == other.model_copy(update={"url": event.url}) for other in unique
        ):
            logger.info(f"Skipping event listed twice: {event.url}")
        else:
            unique.append(event)
    return unique
