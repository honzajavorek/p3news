from collections.abc import Sequence
from datetime import date
from typing import Protocol

from p3news.models import Article
from p3news.sources import novatrojka, praha3, zdopravy


class Source(Protocol):
    URLS: Sequence[str]

    def parse(self, content: bytes, today: date) -> list[Article]: ...


SOURCES: dict[str, Source] = {
    "praha3": praha3,
    "novatrojka": novatrojka,
    "zdopravy": zdopravy,
}
