from datetime import datetime

from pydantic import BaseModel


class Article(BaseModel):
    title: str
    lead: str
    image_url: str | None = None
    url: str
    tags: list[str]
    published_at: datetime


class EnclosedImage(BaseModel):
    media_type: str
    size: int


class Story(Article):
    text: str
    source_name: str
