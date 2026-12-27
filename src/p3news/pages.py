import hashlib
import posixpath
from datetime import datetime

from jinja2 import Environment, PackageLoader, StrictUndefined
from slugify import slugify

from p3news.dates import PRAGUE
from p3news.models import Story, newest_first


SITE_URL = "https://honzajavorek.github.io/p3news/"

ENV = Environment(
    loader=PackageLoader("p3news"), autoescape=True, undefined=StrictUndefined
)


def czech_date(value: datetime) -> str:
    """Format a datetime as a date in Prague, like 21. 12. 2026"""
    local = value.astimezone(PRAGUE)
    return f"{local.day}. {local.month}. {local.year}"


ENV.filters["czech_date"] = czech_date


def article_slug(story: Story) -> str:
    """Return the file name of an article, without an extension"""
    slug = slugify(story.title, max_length=80)
    digest = hashlib.sha256(story.url.encode()).hexdigest()[:8]
    return f"{slug}-{digest}"


def article_path(story: Story) -> str:
    """Return the path of the article page relative to the site root"""
    return f"a/{story.source_slug}/{article_slug(story)}.html"


def picture_path(story: Story) -> str:
    """Return the path of the edited picture relative to the site root"""
    return f"images/{article_slug(story)}.webp"


def render_index(stories: list[Story]) -> str:
    """Render the index page listing stories, the newest first"""
    items = [(story, article_path(story)) for story in newest_first(stories)]
    return ENV.get_template("index.html").render(items=items)


def render_article(story: Story) -> str:
    """Render the page of an article"""
    index_path = posixpath.relpath(
        "index.html", start=posixpath.dirname(article_path(story))
    )
    return ENV.get_template("article.html").render(story=story, index_path=index_path)
