from collections.abc import Sequence
from datetime import date, timedelta
from typing import Protocol, runtime_checkable

import httpx2

from p3news.content import Content
from p3news.models import Article
from p3news.sources import (
    aktualne,
    drbna,
    mestemnakole,
    praha3,
    prahain,
    zdopravy,
)


class Source(Protocol):
    NAME: str

    URLS: Sequence[str]

    # Listings can go years back and the bot posts the oldest articles first
    MAX_AGE: timedelta | None

    # XPaths of elements on pages of articles which aren't part of the article
    DROP: Sequence[str]

    def parse(self, content: bytes, today: date) -> list[Article]: ...


@runtime_checkable
class InlineSource(Protocol):
    NAME: str
    MAX_AGE: timedelta | None

    def fetch(self, client: httpx2.Client) -> list[Article]: ...

    def extract(self, article: Article) -> Content: ...


# The slugs are in URLs of articles on the website, so renaming breaks links
SOURCES: dict[str, Source | InlineSource] = {
    "praha3": praha3,
    # munipolis is disabled, see docs/issues/munipolis.md
    # novatrojka is disabled, see docs/issues/more-sources.md
    "zdopravy": zdopravy,
    "mestemnakole": mestemnakole,
    "drbna": drbna,
    "aktualne": aktualne,
    "prahain": prahain,
}
