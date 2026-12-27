from datetime import date, time

import pytest

from p3news.events import (
    Event,
    drop_repeated,
    keep_unfinished,
    keep_upcoming,
    merge_calendars,
    soonest_first,
)


DAY = date(2027, 1, 5)


def create_event(title: str = "Title", **kwargs) -> Event:
    defaults = {"url": "https://example.com", "starts_on": DAY, "source_name": "Ulita"}
    fields = defaults | kwargs
    return Event(title=title, **({"ends_on": fields["starts_on"]} | fields))


@pytest.fixture
def period_events() -> list[Event]:
    return [
        create_event("past", starts_on=date(2027, 1, 4)),
        create_event("running", starts_on=date(2027, 1, 1), ends_on=DAY),
        create_event("today"),
        create_event("lasting", ends_on=date(2027, 2, 1)),
        create_event("last", starts_on=date(2027, 1, 10)),
        create_event("late", starts_on=date(2027, 1, 11)),
    ]


def test_keep_upcoming(period_events):
    events = keep_upcoming(period_events, DAY, date(2027, 1, 10))

    assert [event.title for event in events] == ["today", "lasting", "last"]


def test_keep_unfinished(period_events):
    events = keep_unfinished(period_events, DAY, date(2027, 1, 10))

    titles = [event.title for event in events]
    assert titles == ["running", "today", "lasting", "last"]


def test_soonest_first():
    events = [
        create_event("evening", starts_at=time(18)),
        create_event("tomorrow", starts_on=date(2027, 1, 6)),
        create_event("morning", starts_at=time(9)),
        create_event("unknown time"),
    ]

    assert [event.title for event in soonest_first(events)] == [
        "unknown time",
        "morning",
        "evening",
        "tomorrow",
    ]


def test_event_listed_twice_is_there_once():
    first = create_event("Jóga", url="https://example.com/8856", starts_at=time(19))
    second = create_event("Jóga", url="https://example.com/8857", starts_at=time(19))

    assert drop_repeated([first, second]) == [first]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"title": "Jóga pro seniory"},
        {"starts_on": date(2027, 1, 6), "ends_on": date(2027, 1, 6)},
        {"ends_on": date(2027, 1, 6)},
        {"starts_at": time(18)},
        {"ends_at": time(21)},
        {"place": "Jinde"},
    ],
    ids=lambda kwargs: next(iter(kwargs)),
)
def test_similar_events_of_one_calendar_stay(kwargs):
    fields = {
        "title": "Jóga",
        "starts_at": time(19),
        "ends_at": time(20),
        "place": "Hasičárna",
    }
    events = [create_event(**fields), create_event(**(fields | kwargs))]

    assert drop_repeated(events) == events


def test_merge_calendars_drops_repeated_events():
    first = create_event("Jóga — Venue", url="https://example.com/8856")
    second = create_event("Jóga — Venue", url="https://example.com/8857")

    assert merge_calendars({"praha3": [first, second]}, set()) == [first]


def test_merge_calendars_ignores_the_city_at_venues_with_own_calendar():
    cinema_event = create_event("Jóga — Kino Aero")
    event = create_event("Jóga")
    city_events = [
        cinema_event,
        create_event("Jóga — Venue"),
        create_event("Only the city has it — Venue"),
        create_event("Jóga — Other hall — Venue"),
        create_event("Jóga — Second venue"),
    ]

    merged = merge_calendars(
        {"praha3": city_events, "venue": [event]},
        {"Venue", "Second venue"},
    )

    assert merged == [cinema_event, event]


@pytest.mark.parametrize("title", ["Jóga", "Venue", "Jóga — Venue Bar", "Venue — Jóga"])
def test_merge_calendars_matches_the_exact_venue(title):
    event = create_event(title)

    assert merge_calendars({"praha3": [event]}, {"Venue"}) == [event]
