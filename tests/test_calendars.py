from datetime import date, datetime, time

import pytest

from p3news.calendars import (
    CALENDARS,
    atrium,
    kultura3,
    novatrojka,
    praha3,
    ulita,
    vozovna,
)
from p3news.events import Event


TODAY = date(2026, 12, 27)

PLACE = "Štítného&nbsp;520/5,  Praha&nbsp;3"


@pytest.fixture
def parse(read_fixture):
    def run(calendar, name: str, replace: tuple[str, str] = ("", "")) -> list[Event]:
        html = read_fixture(f"calendars/{name}.html").decode()
        if replace[0]:
            assert replace[0] in html
            html = html.replace(*replace)
        items = calendar.select(html.encode())
        return [calendar.parse(item, TODAY) for item in items]

    return run


def test_praha3_urls_cover_the_period_by_weeks():
    urls = praha3.get_urls(TODAY, date(2027, 1, 11))

    assert [url.rsplit("=", 1)[1] for url in urls] == [
        "2026-12-21",
        "2026-12-28",
        "2027-01-04",
        "2027-01-11",
    ]


def test_praha3(parse):
    event = parse(praha3, "praha3-2026-12-28")[0]

    assert event == Event(
        title="Vánoční host (3D Company) — Žižkovské divadlo Járy Cimrmana",
        url=(
            "https://www.praha3.cz/aktualne-z-trojky/kalendar-akci"
            "/case:event/id:8273/cgId:5245"
        ),
        starts_on=date(2026, 12, 28),
        ends_on=date(2026, 12, 28),
        starts_at=time(14),
        ends_at=time(15, 15),
        place="Štítného 520/5, Praha 3",
        source_name="Praha 3",
    )


def test_praha3_week_across_years(parse):
    events = parse(praha3, "praha3-2026-12-28")

    assert events[-1].starts_on == date(2027, 1, 1)


def test_praha3_event_ending_after_midnight(parse):
    [event] = [
        event
        for event in parse(praha3, "praha3-2027-01-11")
        if event.title == "Pyžámkový večírek — Nová Trojka"
    ]

    assert (event.starts_on, event.starts_at) == (date(2027, 1, 15), time(18))
    assert (event.ends_on, event.ends_at) == (date(2027, 1, 16), time(9, 30))


def test_praha3_event_without_place(parse):
    event = parse(praha3, "praha3-2026-12-28", (PLACE, "-"))[0]

    assert event.place is None


def test_praha3_unexpected_date_is_an_error(parse):
    with pytest.raises(ValueError, match=r"30\. 12\."):
        parse(praha3, "praha3-2026-12-28", ("28. 12.", "30. 12."))


def test_ulita(parse):
    event = parse(ulita, "ulita")[1]

    assert event == Event(
        title="Kondiční silový trénink leden I.",
        url="https://www.ulita.cz/akce/10090-kondicni-silovy-trenink-leden-i",
        starts_on=date(2027, 1, 4),
        ends_on=date(2027, 1, 4),
        place="Hasičárna - K Lučinám 2591/23, Praha 3",
        source_name="Ulita",
    )


def test_ulita_event_for_several_days(parse):
    event = parse(ulita, "ulita")[-1]

    assert (event.starts_on, event.ends_on) == (date(2027, 1, 17), date(2027, 1, 24))


def test_ulita_skips_event_without_date(parse):
    assert parse(ulita, "ulita")[0] is None


def test_ulita_unknown_date_is_an_error(parse):
    with pytest.raises(ValueError, match="brzy"):
        parse(ulita, "ulita", ("Termín neuveden", "brzy"))


def test_ulita_page_with_several_sessions(parse, read_fixture):
    event = parse(ulita, "ulita")[-1]

    events = ulita.parse_page(event, read_fixture("calendars/ulita-event.html"))

    assert events == [
        event.model_copy(
            update={
                "starts_on": date(2027, 1, 17),
                "ends_on": date(2027, 1, 17),
                "starts_at": time(14),
                "ends_at": time(18),
            }
        ),
        event.model_copy(
            update={
                "starts_on": date(2027, 1, 24),
                "ends_on": date(2027, 1, 24),
                "starts_at": time(15),
                "ends_at": time(17),
            }
        ),
    ]


def test_ulita_page_without_dates_is_an_error(parse):
    event = parse(ulita, "ulita")[-1]

    with pytest.raises(ValueError, match="No dates"):
        ulita.parse_page(event, b"<html><body>Maintenance</body></html>")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "04.01.2027 18:30 – 19:30",
            (datetime(2027, 1, 4, 18, 30), datetime(2027, 1, 4, 19, 30)),
        ),
        (
            "11.01.2027 09:00 – 15.01.2027 16:00",
            (datetime(2027, 1, 11, 9), datetime(2027, 1, 15, 16)),
        ),
    ],
)
def test_ulita_session(text, expected):
    assert ulita.parse_session(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "04.01.2027",
        "04.01.2027 18:30",
        "04.01.2027 18:30 – 17:30",
        "15.01.2027 09:00 – 11.01.2027 16:00",
        "každé pondělí 18:30 – 19:30",
    ],
)
def test_ulita_unknown_session_is_an_error(text):
    with pytest.raises(ValueError, match=text):
        ulita.parse_session(text)


def test_novatrojka(parse):
    event = parse(novatrojka, "novatrojka")[0]

    assert event == Event(
        title="Podpůrná skupina: Patchworková rodina",
        url="https://www.nova-trojka.cz/index.php/event/patchworkova-rodina/",
        starts_on=date(2027, 1, 5),
        ends_on=date(2027, 1, 5),
        starts_at=time(9, 30),
        ends_at=time(11, 30),
        source_name="Nová Trojka",
    )


def test_novatrojka_corrects_last_year(parse):
    [event] = [
        event for event in parse(novatrojka, "novatrojka") if "Konflikty" in event.title
    ]

    assert event.starts_on == date(2027, 1, 19)


@pytest.mark.parametrize(
    ("text", "starts_on", "ends_on"),
    [
        ("úterý 5. 1. 2027", date(2027, 1, 5), date(2027, 1, 5)),
        ("úterý 19.1. 2026", date(2027, 1, 19), date(2027, 1, 19)),
        (
            "pátek 15. 1. – sobota 16. 1. 2026",
            date(2027, 1, 15),
            date(2027, 1, 16),
        ),
        (
            "pátek 29. 1. – sobota 30. 1. 2027",
            date(2027, 1, 29),
            date(2027, 1, 30),
        ),
        (
            "čtvrtek 31. 12. – pátek 1. 1. 2027",
            date(2026, 12, 31),
            date(2027, 1, 1),
        ),
    ],
)
def test_novatrojka_dates(text, starts_on, ends_on):
    assert novatrojka.parse_dates(text, TODAY) == (starts_on, ends_on)


@pytest.mark.parametrize(
    "text",
    [
        "středa 5. 1. 2027",
        "úterý 5. 1.",
        "každé úterý",
        "sobota 15. 1. – sobota 16. 1. 2027",
    ],
)
def test_novatrojka_unknown_dates_are_an_error(text):
    with pytest.raises(ValueError, match=text):
        novatrojka.parse_dates(text, TODAY)


def test_atrium(parse):
    event = parse(atrium, "atrium")[2]

    assert event == Event(
        title="Sousedské deskohraní",
        url="https://atriumzizkov.cz/predstaveni/volnocasove/sousedske-deskohrani/sousedske-deskohrani-8/",
        starts_on=date(2027, 1, 6),
        ends_on=date(2027, 1, 6),
        starts_at=time(17, 30),
        source_name="Atrium Žižkov",
    )


def test_atrium_url_is_not_the_shop_with_tickets(parse):
    event = parse(atrium, "atrium")[3]

    assert event.url == (
        "https://atriumzizkov.cz/predstaveni/hudba/kristina-barta-four-zero/12-02-27-v-20-00/"
    )


def test_atrium_exhibition(parse):
    event = parse(atrium, "atrium")[0]

    assert (event.starts_on, event.ends_on) == (date(2026, 11, 6), date(2027, 4, 4))
    assert event.starts_at is None


def test_vozovna(parse):
    event = parse(vozovna, "vozovna")[0]

    assert event == Event(
        title="Kurz fermentace – základy kvašení",
        url="https://kcvozovna.cz/predstaveni/komunitni/kurz-fermentace-2/06-01-27-v-17-00/",
        starts_on=date(2027, 1, 6),
        ends_on=date(2027, 1, 6),
        starts_at=time(17),
        source_name="KC Vozovna",
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("středa 6. 1. 27 v 16 h", (date(2027, 1, 6), date(2027, 1, 6), time(16))),
        ("středa 6. 1. 27 v 17.30", (date(2027, 1, 6), date(2027, 1, 6), time(17, 30))),
        ("pátek 12. 2. 27 ve 20 h", (date(2027, 2, 12), date(2027, 2, 12), time(20))),
        ("1. 10. 26 — 31. 12. 26", (date(2026, 10, 1), date(2026, 12, 31), None)),
    ],
)
def test_kultura3_dates(text, expected):
    assert kultura3.parse_date_time(text, TODAY) == expected


@pytest.mark.parametrize(
    ("text", "today", "expected"),
    [
        ("středa 6. 1. v 16 h", date(2027, 1, 1), (date(2027, 1, 6), time(16))),
        ("středa 13. 1. v 10.30", date(2027, 1, 1), (date(2027, 1, 13), time(10, 30))),
        ("pátek 12. 2. ve 20 h", date(2027, 1, 1), (date(2027, 2, 12), time(20))),
        ("čtvrtek 31. 12. v 18 h", date(2026, 12, 27), (date(2026, 12, 31), time(18))),
    ],
)
def test_kultura3_dates_without_year_are_this_year(text, today, expected):
    day, starts_at = expected

    assert kultura3.parse_date_time(text, today) == (day, day, starts_at)


def test_kultura3_date_without_year_in_another_year_is_an_error():
    with pytest.raises(ValueError, match="Day of the week"):
        kultura3.parse_date_time("středa 6. 1. v 16 h", TODAY)


@pytest.mark.parametrize("calendar", [atrium, vozovna])
def test_kultura3_calendars_know_current_year(read_fixture, calendar):
    name = calendar.__name__.rsplit(".", 1)[1]
    html = read_fixture(f"calendars/{name}.html").decode()
    html = html.replace("6.\xa01.\xa027 v", "6.\xa01. v")
    assert "středa 6.\xa01. v" in html
    items = calendar.select(html.encode())

    events = [calendar.parse(item, date(2027, 1, 1)) for item in items]

    assert date(2027, 1, 6) in {event.starts_on for event in events if event.starts_at}


@pytest.mark.parametrize(
    "text",
    [
        "úterý 6. 1. 27 v 16 h",
        "středa 6. 1. 27",
        "středa 6. 1. 27 v 16",
        "4. 4. 27 — 6. 11. 26",
        "každou středu",
    ],
)
def test_kultura3_unknown_dates_are_an_error(text):
    with pytest.raises(ValueError, match=text):
        kultura3.parse_date_time(text, TODAY)


@pytest.mark.parametrize("calendar", CALENDARS.values())
def test_page_without_events_is_an_error(calendar):
    with pytest.raises(ValueError, match="No events"):
        calendar.select(b"<html><body>Maintenance</body></html>")


def test_praha3_week_without_events():
    html = b'<div class="calendar"><div class="calendar-item"></div></div>'

    assert praha3.select(html) == []


def test_praha3_renamed_wrappers_do_not_lose_events(parse, read_fixture):
    html = read_fixture("calendars/praha3-2026-12-28.html")
    count = html.count(b'class="item-event"')

    renamed = html.replace(b'"item-event"', b'"x"').replace(b'"item-events"', b'"y"')

    assert count > 0
    assert len(praha3.select(renamed)) == count


def test_praha3_unknown_markup_of_event_is_an_error(parse):
    with pytest.raises(AttributeError):
        parse(praha3, "praha3-2026-12-28", ("event-time", "renamed"))
