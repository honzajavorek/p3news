from collections.abc import Sequence
from datetime import date, timedelta
from typing import Protocol

from p3news.models import Article
from p3news.sources import (
    aktualne,
    drbna,
    mestemnakole,
    novatrojka,
    praha3,
    ulita,
    zdopravy,
)


class Source(Protocol):
    URLS: Sequence[str]

    # Listings can go years back and the bot posts the oldest articles first
    MAX_AGE: timedelta | None

    # Without dates, articles are dated by the day they first got to our feed
    HAS_DATES: bool

    def parse(self, content: bytes, today: date) -> list[Article]: ...


SOURCES: dict[str, Source] = {
    "praha3": praha3,
    "novatrojka": novatrojka,
    "zdopravy": zdopravy,
    "mestemnakole": mestemnakole,
    "drbna": drbna,
    "aktualne": aktualne,
    "ulita": ulita,
}
