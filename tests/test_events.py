from datetime import date, time

import pytest

from p3news.calendars import atrium, novatrojka, ulita, vozovna
from p3news.events import (
    Event,
    drop_duplicates,
    drop_repeated,
    keep_upcoming,
    merge_calendars,
    soonest_first,
)


DAY = date(2027, 1, 5)


def create_event(title: str = "Title", **kwargs) -> Event:
    defaults = {"url": "https://example.com", "starts_on": DAY, "source_name": "Ulita"}
    fields = defaults | kwargs
    return Event(title=title, **({"ends_on": fields["starts_on"]} | fields))


def test_keep_upcoming():
    events = [
        create_event("past", starts_on=date(2027, 1, 4)),
        create_event("lasting", starts_on=date(2027, 1, 1), ends_on=DAY),
        create_event("today"),
        create_event("last", starts_on=date(2027, 1, 10)),
        create_event("late", starts_on=date(2027, 1, 11)),
    ]

    upcoming = keep_upcoming(events, DAY, date(2027, 1, 10))

    assert [event.title for event in upcoming] == ["lasting", "today", "last"]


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


@pytest.mark.parametrize(
    ("title", "city_title", "venues"),
    [
        (
            "Kondiční cvičení (možno s dětmi do 1 roku) leden I.",
            "Kondiční cvičení s dětmi — Komunitní centrum Hasičárna",
            ulita.VENUES,
        ),
        ("PUB KVÍZ - leden", "Pub kvíz — Komunitní centrum Hasičárna", ulita.VENUES),
        (
            "Keramická dílna STŘEVÍC",
            "Keramická dílna Střevíc — DDM Praha 3 Ulita",
            ulita.VENUES,
        ),
        (
            "Rodiče dětí do 1 roku",
            "Podpůrná skupina pro rodiče do 1 roku — Nová Trojka",
            novatrojka.VENUES,
        ),
        (
            "Louis Sclavis a Benjamin Moussay",
            "Koncert Louis Sclavis a Benjamin Moussay — Atrium Žižkov",
            atrium.VENUES,
        ),
        (
            "Kurz fermentace – kimči",
            "Kurz fermentace: Kimči — KC Vozovna",
            vozovna.VENUES,
        ),
    ],
)
def test_event_listed_by_the_city_is_duplicate(title, city_title, venues):
    city = [create_event(city_title, starts_at=time(9))]

    assert drop_duplicates([create_event(title)], city, venues) == []


@pytest.mark.parametrize(
    ("city_title", "kwargs"),
    [
        ("Jóga v rovnováze — Atrium Žižkov", {}),
        ("Jóga v rovnováze", {}),
        ("Grafická dílna — Komunitní centrum Hasičárna", {}),
        (
            "Jóga v rovnováze — Komunitní centrum Hasičárna",
            {"starts_on": date(2027, 1, 6)},
        ),
        (
            "Jóga v rovnováze — Komunitní centrum Hasičárna",
            {"starts_at": time(10)},
        ),
    ],
    ids=["other venue", "no venue", "other title", "other day", "other time"],
)
def test_different_event_is_not_duplicate(city_title, kwargs):
    event = create_event("Jóga v rovnováze", starts_at=time(9))
    city = [create_event(city_title, **({"starts_at": time(9)} | kwargs))]

    assert drop_duplicates([event], city, ulita.VENUES) == [event]


def test_event_for_several_days_is_duplicate_of_one_of_them():
    event = create_event("Keramická dílna", ends_on=date(2027, 1, 12))
    city = [
        create_event("Keramická dílna — DDM Praha 3 Ulita", starts_on=date(2027, 1, 12))
    ]

    assert drop_duplicates([event], city, ulita.VENUES) == []


@pytest.mark.parametrize(
    ("title", "is_duplicate"),
    [("Jóga ráno venku dnes", True), ("Jóga zítra venku dnes", False)],
)
def test_duplicates_share_at_least_half_of_words(title, is_duplicate):
    event = create_event(title)
    city = [create_event("Jóga ráno pro seniory — Komunitní centrum Hasičárna")]

    remaining = drop_duplicates([event], city, ulita.VENUES)

    assert remaining == ([] if is_duplicate else [event])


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

    assert merge_calendars({"praha3": [first, second]}, {"praha3": []}) == [first]


def test_merge_calendars():
    city_event = create_event("Jóga — Venue")
    other_event = create_event("Kvíz")

    merged = merge_calendars(
        {"praha3": [city_event], "venue": [create_event("Jóga"), other_event]},
        {"praha3": [], "venue": ["Venue"]},
    )

    assert merged == [city_event, other_event]


def test_merge_calendars_without_the_city():
    event = create_event("Jóga")

    assert merge_calendars({"venue": [event]}, {"venue": ["Venue"]}) == [event]
