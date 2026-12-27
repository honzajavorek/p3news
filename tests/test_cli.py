import logging
import re
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from io import BytesIO
from types import SimpleNamespace

import feedparser
import httpx2
import pytest
from bs4 import BeautifulSoup
from click.testing import CliRunner
from PIL import Image, ImageColor
from pydantic import TypeAdapter

from p3news import cli
from p3news.events import Event
from p3news.models import Article, Story
from p3news.pages import SITE_URL, STYLESHEET, article_path, page_picture_path
from p3news.web import create_client


def create_source(
    url: str, articles: list[Article], max_age: timedelta | None = None
) -> SimpleNamespace:
    return SimpleNamespace(
        NAME="Up",
        URLS=[url],
        MAX_AGE=max_age,
        DROP=[],
        parse=lambda content, today: articles,
    )


FIRST_PARAGRAPH = (
    "Radnice v úterý oznámila, že opraví chodníky v ulicích kolem náměstí."
    " Práce začnou na jaře a potrvají do konce léta."
)
SECOND_PARAGRAPH = (
    "Obyvatelé okolních domů se o uzavírkách dozvědí z letáků ve vchodech."
    " Tramvaje budou po celou dobu jezdit bez omezení."
)
ARTICLE_PAGE = (
    f"<html><body><article><h1>Title</h1><p>{FIRST_PARAGRAPH}</p>"
    f"<p>{SECOND_PARAGRAPH}</p></article></body></html>"
)


PICTURE_URL = "https://example.com/picture.webp"
OPINION_PICTURE_URL = "https://example.com/nazory-opozice.jpg"


def create_picture() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (600, 337), "navy").save(buffer, format="WEBP")
    return buffer.getvalue()


PICTURE = create_picture()


@pytest.fixture
def build(tmp_path, monkeypatch):
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "down.example" or request.url.path == "/broken":
            return httpx2.Response(404)
        if request.url.path == "/picture.webp":
            headers = {"Content-Type": "image/webp"}
            return httpx2.Response(200, content=PICTURE, headers=headers)
        if request.url.path == "/empty":
            return httpx2.Response(200, html="<html><body></body></html>")
        return httpx2.Response(200, html=ARTICLE_PAGE)

    client = create_client(httpx2.MockTransport(handler))
    monkeypatch.setattr(cli, "create_client", lambda: client)

    def run(sources: dict, calendars: dict | None = None):
        monkeypatch.setattr(cli, "SOURCES", sources)
        monkeypatch.setattr(cli, "CALENDARS", calendars or {})
        feed_path = tmp_path / "site" / "feed.xml"
        articles_path = tmp_path / "articles.json"
        result = CliRunner().invoke(
            cli.main,
            ["build", "-o", str(feed_path), "-a", str(articles_path), "--wait", "0"],
        )
        return result, feed_path, articles_path

    return run


def test_build_writes_feed_and_articles(build, create_article):
    article = create_article()

    result, feed_path, articles_path = build(
        {"up": create_source("https://up.example", [article])}
    )

    assert result.exit_code == 0, result.output
    assert len(feedparser.parse(feed_path.read_bytes()).entries) == 1
    [story] = TypeAdapter(list[Story]).validate_json(articles_path.read_bytes())
    assert (story.url, story.source_name) == (article.url, "Up")
    assert SECOND_PARAGRAPH in story.text


def test_build_writes_pages(build, create_article):
    result, feed_path, _ = build(
        {"up": create_source("https://up.example", [create_article()])}
    )

    assert result.exit_code == 0, result.output
    index = (feed_path.parent / "index.html").read_text(encoding="utf-8")
    [link] = re.findall(r'href="(a/up/[^"]+)"', index)
    page = (feed_path.parent / link).read_text(encoding="utf-8")
    assert SECOND_PARAGRAPH in page
    [stylesheet] = re.findall(r'<link rel="stylesheet" href="([^"]+)"', page)
    css = (feed_path.parent / link).parent / stylesheet
    assert css.resolve() == (feed_path.parent / "style.css").resolve()
    assert css.read_bytes() == STYLESHEET.read_bytes()
    [link_back] = re.findall(r'href="([^"]+index\.html)"', page)
    assert (feed_path.parent / link / ".." / link_back).resolve() == (
        feed_path.parent / "index.html"
    ).resolve()


def test_build_takes_lead_from_text(build, create_article):
    article = create_article(lead=None)

    _, feed_path, articles_path = build(
        {"up": create_source("https://up.example", [article])}
    )

    [entry] = feedparser.parse(feed_path.read_bytes()).entries
    assert entry.summary == FIRST_PARAGRAPH
    [story] = TypeAdapter(list[Story]).validate_json(articles_path.read_bytes())
    assert story.lead == FIRST_PARAGRAPH


def test_build_prefixes_titles_with_authors(build, create_article):
    author = "Jana Valová (Strana zelených), opoziční zastupitelka"
    article = create_article(lead=author, author_in_lead=True)

    result, feed_path, articles_path = build(
        {"up": create_source("https://up.example", [article])}
    )

    assert result.exit_code == 0, result.output
    [entry] = feedparser.parse(feed_path.read_bytes()).entries
    assert entry.title == "Jana Valová: Title a"
    [story] = TypeAdapter(list[Story]).validate_json(articles_path.read_bytes())
    assert (story.title, story.lead) == ("Jana Valová: Title a", author)


def test_build_leaves_out_articles_with_unknown_author(build, create_article):
    articles = [create_article("x", author_in_lead=True), create_article("a")]

    result, feed_path, _ = build({"up": create_source("https://up.example", articles)})

    assert result.exit_code == 1
    assert "Failed articles: https://example.com/x" in result.output
    [entry] = feedparser.parse(feed_path.read_bytes()).entries
    assert entry.link == "https://example.com/a"


@pytest.mark.parametrize("slug", ["broken", "empty"])
def test_build_leaves_out_broken_articles(build, create_article, slug):
    broken = create_article(slug, lead=None)
    articles = [broken, create_article("a", lead=None)]

    result, feed_path, articles_path = build(
        {"up": create_source("https://up.example", articles)}
    )

    assert result.exit_code == 1
    assert f"Failed articles: https://example.com/{slug}" in result.output
    [entry] = feedparser.parse(feed_path.read_bytes()).entries
    assert entry.link == "https://example.com/a"
    index = (feed_path.parent / "index.html").read_text(encoding="utf-8")
    assert "Title a" in index
    assert f"Title {slug}" not in index
    [story] = TypeAdapter(list[Story]).validate_json(articles_path.read_bytes())
    assert story.url == "https://example.com/a"


def test_build_writes_nothing_when_all_articles_fail(build, create_article):
    result, feed_path, articles_path = build(
        {"up": create_source("https://up.example", [create_article("broken")])}
    )

    assert result.exit_code == 1
    assert "Failed articles: https://example.com/broken" in result.output
    assert "No articles found" not in result.output
    assert not feed_path.exists()
    assert not (feed_path.parent / "index.html").exists()
    assert not articles_path.exists()


def test_build_publishes_other_sources_when_one_fails(build, create_article):
    result, feed_path, _ = build(
        {
            "down": create_source("https://down.example", []),
            "up": create_source("https://up.example", [create_article()]),
        }
    )

    assert result.exit_code == 1
    assert "down" in result.output
    assert len(feedparser.parse(feed_path.read_bytes()).entries) == 1


def test_build_writes_nothing_when_all_sources_fail(build):
    result, feed_path, articles_path = build(
        {"down": create_source("https://down.example", [])}
    )

    assert result.exit_code == 1
    assert not feed_path.exists()
    assert not articles_path.exists()


def test_build_does_not_publish_empty_feed(build):
    result, feed_path, _ = build(
        {
            "down": create_source("https://down.example", []),
            "nothing-relevant": create_source("https://up.example", []),
        }
    )

    assert result.exit_code == 1
    assert "Failed sources: down" in result.output
    assert not feed_path.exists()


def create_opinion(
    create_article, slug: str = "a", author: str = "Michal Papež", **kwargs
) -> Article:
    defaults = {
        "lead": f"{author} (ODS)",
        "author_in_lead": True,
        "image_url": OPINION_PICTURE_URL,
    }
    return create_article(slug, **(defaults | kwargs))


def test_build_adds_photo_of_author(build, create_article):
    result, feed_path, articles_path = build(
        {"up": create_source("https://up.example", [create_opinion(create_article)])}
    )

    assert result.exit_code == 0, result.output
    [path] = (feed_path.parent / "images").iterdir()
    with Image.open(path) as image:
        assert (image.format, image.size) == ("WEBP", (600, 337))
        border_color = image.convert("RGB").getpixel((184, 168))
    mint = ImageColor.getrgb("#A4E7CD")
    assert border_color == pytest.approx(mint, abs=12)
    [story] = TypeAdapter(list[Story]).validate_json(articles_path.read_bytes())
    assert story.author == "Michal Papež"
    assert story.image_path == path
    assert story.image_url == f"{SITE_URL}images/{path.name}"
    [entry] = feedparser.parse(feed_path.read_bytes()).entries
    [enclosure] = entry.enclosures
    assert (enclosure.href, enclosure.type) == (story.image_url, "image/webp")
    assert int(enclosure.length) == path.stat().st_size
    page = (feed_path.parent / article_path(story)).read_text(encoding="utf-8")
    # The page has its own smaller version, the rest links the drawn picture
    assert story.image_url not in page
    with Image.open(feed_path.parent / page_picture_path(story)) as image:
        assert image.convert("RGB").getpixel((184, 168)) == pytest.approx(mint, abs=12)


def test_build_keeps_picture_without_photo_of_author(build, create_article, caplog):
    caplog.set_level(logging.INFO)
    article = create_opinion(
        create_article, author="Nikdo Neznámý", image_url=PICTURE_URL
    )

    result, feed_path, articles_path = build(
        {"up": create_source("https://up.example", [article])}
    )

    assert result.exit_code == 0, result.output
    [story] = TypeAdapter(list[Story]).validate_json(articles_path.read_bytes())
    assert (story.image_url, story.image_path) == (PICTURE_URL, None)
    assert not (feed_path.parent / "images").exists()
    assert "No photo of Nikdo Neznámý" in caplog.text


def test_build_leaves_out_opinion_with_unknown_picture(build, create_article):
    articles = [
        create_opinion(create_article, "x", image_url=PICTURE_URL),
        create_opinion(create_article, "a"),
    ]

    result, feed_path, _ = build({"up": create_source("https://up.example", articles)})

    assert result.exit_code == 1
    assert "Failed articles: https://example.com/x" in result.output
    [entry] = feedparser.parse(feed_path.read_bytes()).entries
    assert entry.link == "https://example.com/a"


def test_build_keeps_picture_of_other_articles(build, create_article):
    article = create_article(lead="Michal Papež (ODS)", image_url=PICTURE_URL)

    result, feed_path, articles_path = build(
        {"up": create_source("https://up.example", [article])}
    )

    assert result.exit_code == 0, result.output
    [story] = TypeAdapter(list[Story]).validate_json(articles_path.read_bytes())
    assert (story.image_url, story.image_path) == (PICTURE_URL, None)
    assert not (feed_path.parent / "images").exists()
    path = feed_path.parent / page_picture_path(story)
    with Image.open(path) as image:
        assert (image.format, image.size) == ("WEBP", story.picture_size)
    page = path.with_suffix(".html").read_text(encoding="utf-8")
    assert f'<img src="{path.name}" width="600" height="337"' in page
    assert PICTURE_URL not in page
    [entry] = feedparser.parse(feed_path.read_bytes()).entries
    [enclosure] = entry.enclosures
    assert (enclosure.href, enclosure.type) == (PICTURE_URL, "image/webp")
    assert int(enclosure.length) == len(PICTURE)


def test_build_leaves_out_only_article_with_broken_picture(build, create_article):
    articles = [
        create_article("x", image_url="https://example.com/broken"),
        create_article("a", image_url=PICTURE_URL),
    ]

    result, feed_path, _ = build({"up": create_source("https://up.example", articles)})

    assert result.exit_code == 1
    assert "Failed articles: https://example.com/x" in result.output
    [entry] = feedparser.parse(feed_path.read_bytes()).entries
    assert entry.link == "https://example.com/a"


def test_post_requires_access_token(tmp_path, monkeypatch):
    monkeypatch.delenv("MASTODON_ACCESS_TOKEN", raising=False)
    articles_path = tmp_path / "articles.json"
    articles_path.write_text("[]")

    result = CliRunner().invoke(cli.main, ["post", "-a", str(articles_path)])

    assert result.exit_code == 2
    assert "--access-token" in result.output


@pytest.mark.parametrize(
    ("max_age", "expected_count"), [(timedelta(days=30), 1), (None, 2)]
)
def test_build_applies_max_age_of_source(
    build, create_article, max_age, expected_count
):
    now = datetime.now(UTC)
    articles = [
        create_article("new", published_at=now),
        create_article("old", published_at=now - timedelta(days=40)),
    ]

    _, feed_path, _ = build(
        {"up": create_source("https://up.example", articles, max_age)}
    )

    entries = feedparser.parse(feed_path.read_bytes()).entries
    assert len(entries) == expected_count


def test_keep_recent_includes_the_last_day(create_article):
    articles = [create_article("a", day=2), create_article("b", day=1)]

    recent = cli.keep_recent(articles, date(2026, 12, 12), timedelta(days=10))

    assert recent == [articles[0]]


def create_calendar(
    url: str,
    titles: list[str],
    days: int = 1,
    venues: tuple[str, ...] = (),
    parse_page: Callable[[Event, bytes], list[Event]] | None = None,
) -> SimpleNamespace:
    starts_on = datetime.now(cli.PRAGUE).date() + timedelta(days=days)

    def parse(title: str, today: date) -> Event | None:
        if title == "undated":
            return None
        if title == "broken":
            raise ValueError("Unexpected date")
        return Event(
            title=title,
            url=f"https://example.com/{title}",
            starts_on=starts_on,
            ends_on=starts_on,
            source_name="Calendar",
        )

    return SimpleNamespace(
        NAME="Calendar",
        VENUES=venues,
        get_urls=lambda first_day, last_day: [url],
        select=lambda content: titles,
        parse=parse,
        parse_page=parse_page,
    )


@pytest.fixture
def build_calendars(build, create_article):
    def run(calendars: dict):
        result, feed_path, _ = build(
            {"up": create_source("https://up.example", [create_article()])}, calendars
        )
        index = (feed_path.parent / "index.html").read_text(encoding="utf-8")
        soup = BeautifulSoup(index, "html.parser")
        return result, [link.get_text() for link in soup("ul")[1]("a")]

    return run


def test_build_merges_calendars(build_calendars):
    result, titles = build_calendars(
        {
            "praha3": create_calendar("https://up.example", ["Jóga — Venue"]),
            "venue": create_calendar(
                "https://up.example", ["Jóga", "Kvíz", "undated"], venues=("Venue",)
            ),
        }
    )

    assert result.exit_code == 0, result.output
    assert titles == ["Jóga", "Kvíz"]


def test_build_leaves_out_distant_events(build_calendars):
    _, titles = build_calendars(
        {"venue": create_calendar("https://up.example", ["Jóga"], days=31)}
    )

    assert titles == []


def test_build_leaves_out_broken_events(build_calendars):
    result, titles = build_calendars(
        {
            "venue": create_calendar(
                "https://up.example", ["broken", "Jóga"], venues=("Venue",)
            )
        }
    )

    assert result.exit_code == 1
    assert "Failed calendars: venue" in result.output
    assert titles == ["Jóga"]


def test_build_publishes_other_calendars_when_one_fails(build_calendars):
    result, titles = build_calendars(
        {
            "praha3": create_calendar("https://down.example", ["Jóga — Venue"]),
            "venue": create_calendar("https://up.example", ["Jóga"], venues=("Venue",)),
        }
    )

    assert result.exit_code == 1
    assert "Failed calendars: praha3" in result.output
    assert titles == ["Jóga"]


def test_build_ignores_the_city_even_if_calendar_of_the_venue_fails(build_calendars):
    result, titles = build_calendars(
        {
            "praha3": create_calendar(
                "https://up.example", ["Jóga — Venue", "Film — Kino Aero"]
            ),
            "venue": create_calendar(
                "https://down.example", ["Jóga"], venues=("Venue",)
            ),
        }
    )

    assert result.exit_code == 1
    assert "Failed calendars: venue" in result.output
    assert titles == ["Film — Kino Aero"]


def test_build_reads_pages_of_events(build_calendars):
    def parse_page(event: Event, content: bytes) -> list[Event]:
        assert SECOND_PARAGRAPH in content.decode()
        return [
            event.model_copy(
                update={
                    "title": f"{event.title} {days}",
                    "starts_on": event.starts_on + timedelta(days=days),
                    "ends_on": event.ends_on + timedelta(days=days),
                }
            )
            for days in (-2, 0, 7, 30)
        ]

    result, titles = build_calendars(
        {"venue": create_calendar("https://up.example", ["A"], parse_page=parse_page)}
    )

    assert result.exit_code == 0, result.output
    assert titles == ["A 0", "A 7"]


def test_build_reads_pages_only_of_upcoming_events(build_calendars):
    def parse_page(event: Event, content: bytes) -> list[Event]:
        raise AssertionError("Not to be called")

    result, titles = build_calendars(
        {
            "venue": create_calendar(
                "https://up.example", ["A"], days=31, parse_page=parse_page
            )
        }
    )

    assert result.exit_code == 0, result.output
    assert titles == []


def test_build_leaves_out_events_with_broken_pages(build_calendars):
    # The path /broken doesn't exist
    calendar = create_calendar(
        "https://up.example",
        ["Broken", "A"],
        parse_page=lambda event, content: [event],
    )
    parse = calendar.parse
    calendar.parse = lambda title, today: parse(title, today).model_copy(
        update={"url": f"https://example.com/{title.lower()}"}
    )

    result, titles = build_calendars({"venue": calendar})

    assert result.exit_code == 1
    assert "Failed calendars: venue" in result.output
    assert titles == ["A"]


def create_running_calendar(**kwargs) -> SimpleNamespace:
    """Create a calendar with an event which started yesterday and ends in a week"""
    calendar = create_calendar("https://up.example", ["A"], days=-1, **kwargs)
    parse = calendar.parse

    def parse_running(title: str, today: date) -> Event:
        event = parse(title, today)
        return event.model_copy(update={"ends_on": event.ends_on + timedelta(days=8)})

    calendar.parse = parse_running
    return calendar


def test_build_leaves_out_events_which_started_before_today(build_calendars):
    result, titles = build_calendars({"venue": create_running_calendar()})

    assert result.exit_code == 0, result.output
    assert titles == []


def test_build_keeps_next_sessions_of_events_which_started(build_calendars):
    def parse_page(event: Event, content: bytes) -> list[Event]:
        first = {"title": "First", "ends_on": event.starts_on}
        second = {"title": "Second", "starts_on": event.ends_on}
        return [event.model_copy(update=first), event.model_copy(update=second)]

    result, titles = build_calendars(
        {"venue": create_running_calendar(parse_page=parse_page)}
    )

    assert result.exit_code == 0, result.output
    assert titles == ["Second"]
