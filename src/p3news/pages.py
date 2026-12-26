import hashlib
from datetime import datetime
from zoneinfo import ZoneInfo

from jinja2 import Environment, PackageLoader, StrictUndefined
from slugify import slugify

from p3news.models import Story


PRAGUE = ZoneInfo("Europe/Prague")

ENV = Environment(
    loader=PackageLoader("p3news"), autoescape=True, undefined=StrictUndefined
)


def czech_date(value: datetime) -> str:
    """Format a datetime as a date in Prague, like 21. 12. 2026"""
    local = value.astimezone(PRAGUE)
    return f"{local.day}. {local.month}. {local.year}"


ENV.filters["czech_date"] = czech_date


def article_path(story: Story) -> str:
    """Return the path of the article page relative to the site root"""
    slug = slugify(story.title, max_length=80)
    digest = hashlib.sha256(story.url.encode()).hexdigest()[:8]
    return f"articles/{slug}-{digest}.html"


def render_index(stories: list[Story]) -> str:
    """Render the index page listing stories, the newest first"""
    newest_first = sorted(stories, key=lambda s: s.published_at, reverse=True)
    items = [(story, article_path(story)) for story in newest_first]
    return ENV.get_template("index.html").render(items=items)


def render_article(story: Story) -> str:
    """Render the page of an article"""
    return ENV.get_template("article.html").render(story=story)
