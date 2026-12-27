from datetime import date, time

import pytest

from p3news.calendars import CALENDARS, novatrojka, praha3, ulita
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
