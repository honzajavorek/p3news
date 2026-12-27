from datetime import datetime
from operator import attrgetter
from pathlib import Path

from pydantic import BaseModel


class Article(BaseModel):
    title: str
    lead: str | None = None
    image_url: str | None = None
    image_path: Path | None = None
    url: str
    tags: list[str]
    published_at: datetime
    author_in_lead: bool = False


class EnclosedImage(BaseModel):
    media_type: str
    size: int


class Story(Article):
    lead: str
    text: str
    source_name: str
    source_slug: str
    author: str | None = None
    image: EnclosedImage | None = None
    picture_size: tuple[int, int] | None = None


def newest_first[T: Article](articles: list[T]) -> list[T]:
    return sorted(articles, key=attrgetter("published_at"), reverse=True)
