from collections.abc import Callable, Sequence
from datetime import date
from typing import Protocol

from bs4 import Tag

from p3news.calendars import atrium, novatrojka, praha3, ulita, vozovna
from p3news.events import Event


class Calendar(Protocol):
    NAME: str

    # How the calendar of Praha 3 calls places whose events are in this calendar,
    # it's then ignored for them
    VENUES: Sequence[str]

    # Gets an upcoming event and the content of its page, returns the event with
    # details from there, or more events if it takes place several times. None if
    # the list has everything and pages aren't to be downloaded.
    parse_page: Callable[[Event, bytes], list[Event]] | None

    def get_urls(self, first_day: date, last_day: date) -> list[str]: ...

    def select(self, content: bytes) -> list[Tag]: ...

    # Returns None if the event is to be skipped
    def parse(self, item: Tag, today: date) -> Event | None: ...


CALENDARS: dict[str, Calendar] = {
    "praha3": praha3,
    "ulita": ulita,
    "novatrojka": novatrojka,
    "atrium": atrium,
    "vozovna": vozovna,
}
