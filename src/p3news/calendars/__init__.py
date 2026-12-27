from collections.abc import Sequence
from datetime import date
from typing import Protocol

from bs4 import Tag

from p3news.calendars import atrium, novatrojka, praha3, ulita, vozovna
from p3news.events import Event


class Calendar(Protocol):
    NAME: str

    # How the calendar of Praha 3 calls places whose events are in this calendar
    VENUES: Sequence[str]

    def get_urls(self, first_day: date, last_day: date) -> list[str]: ...

    def select(self, content: bytes) -> list[Tag]: ...

    # Returns None if the event is to be skipped
    def parse(self, item: Tag, today: date) -> Event | None: ...


# The other calendars are compared with the one of Praha 3 to find duplicates
CALENDARS: dict[str, Calendar] = {
    "praha3": praha3,
    "ulita": ulita,
    "novatrojka": novatrojka,
    "atrium": atrium,
    "vozovna": vozovna,
}
