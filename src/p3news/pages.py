import hashlib
import posixpath
from datetime import date, datetime, time
from pathlib import Path

from jinja2 import Environment, PackageLoader, StrictUndefined
from slugify import slugify

from p3news.dates import PRAGUE
from p3news.events import Event, soonest_first
from p3news.models import Story, newest_first


SITE_URL = "https://honzajavorek.github.io/p3news/"

STYLESHEET = Path(__file__).parent / "static" / "style.css"

ENV = Environment(
    loader=PackageLoader("p3news"), autoescape=True, undefined=StrictUndefined
)


def czech_date(value: datetime) -> str:
    """Format a datetime as a date in Prague, like 21. 12. 2026"""
    return format_date(value.astimezone(PRAGUE))


def czech_period(event: Event) -> str:
    """Format when an event takes place, like 5. 1. 2027, 9:30–11:30"""
    start = format_date(event.starts_on) + format_time(event.starts_at, ", ")
    if event.ends_on == event.starts_on:
        return start + format_time(event.ends_at, "–")
    return f"{start} – {format_date(event.ends_on)}{format_time(event.ends_at, ', ')}"


def format_date(value: date) -> str:
    return f"{value.day}. {value.month}. {value.year}"


def format_time(value: time | None, prefix: str) -> str:
    return f"{prefix}{value.hour}:{value.minute:02}" if value else ""


ENV.filters["czech_date"] = czech_date
ENV.filters["czech_period"] = czech_period


def article_slug(story: Story) -> str:
    """Return the file name of an article, without an extension"""
    slug = slugify(story.title, max_length=80)
    digest = hashlib.sha256(story.url.encode()).hexdigest()[:8]
    return f"{slug}-{digest}"


def article_path(story: Story) -> str:
    """Return the path of the article page relative to the site root"""
    return f"a/{story.source_slug}/{article_slug(story)}.html"


def page_picture_path(story: Story) -> str:
    """Return the path of the picture on the article page relative to the site root"""
    return posixpath.splitext(article_path(story))[0] + ".webp"


def picture_path(story: Story) -> str:
    """Return the path of the edited picture relative to the site root"""
    return f"images/{article_slug(story)}.webp"


def render_index(stories: list[Story], events: list[Event]) -> str:
    """Render the index page listing stories and events"""
    items = [(story, article_path(story)) for story in newest_first(stories)]
    return ENV.get_template("index.html").render(
        items=items, events=soonest_first(events), root_path=""
    )


def render_article(story: Story) -> str:
    """Render the page of an article"""
    root_path = posixpath.relpath(".", start=posixpath.dirname(article_path(story)))
    return ENV.get_template("article.html").render(
        story=story,
        root_path=f"{root_path}/",
        picture_url=posixpath.basename(page_picture_path(story)),
    )
