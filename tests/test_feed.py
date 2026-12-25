from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import feedparser

from p3news.feed import build_feed, parse_published_dates
from p3news.models import EnclosedImage


def test_newest_article_is_first(create_article):
    articles = [create_article("a", 1), create_article("c", 3), create_article("b", 2)]

    feed = feedparser.parse(build_feed(articles, {}))

    assert [entry.title for entry in feed.entries] == ["Title c", "Title b", "Title a"]


def test_updated_dates_come_from_articles(create_article):
    articles = [create_article("a", 1), create_article("b", 2)]

    feed = feedparser.parse(build_feed(articles, {}))

    assert [entry.updated for entry in feed.entries] == [
        "2026-12-02T00:00:00+00:00",
        "2026-12-01T00:00:00+00:00",
    ]
    assert feed.feed.updated == "2026-12-02T00:00:00+00:00"


def test_entry(create_article):
    article = create_article(
        tags=["Názory zastupitelů"], image_url="https://example.com/a.jpg"
    )
    image = EnclosedImage(media_type="image/webp", size=123)

    entry = feedparser.parse(
        build_feed([article], {"https://example.com/a.jpg": image})
    ).entries[0]

    assert entry.id == entry.link == "https://example.com/a"
    assert entry.summary == "Lead a"
    assert datetime(*entry.published_parsed[:6], tzinfo=UTC) == article.published_at
    assert entry.tags[0].term == "nazory-zastupitelu"
    assert entry.tags[0].label == "Názory zastupitelů"
    assert entry.enclosures[0].href == "https://example.com/a.jpg"
    assert entry.enclosures[0].type == "image/webp"
    assert entry.enclosures[0].length == "123"


def test_published_dates_survive_round_trip(create_article):
    midnight = datetime(2026, 12, 25, tzinfo=ZoneInfo("Europe/Prague"))
    feed = build_feed([create_article("a", published_at=midnight)], {})

    dates = parse_published_dates(feed)

    assert {url: date.isoformat() for url, date in dates.items()} == {
        "https://example.com/a": "2026-12-25T00:00:00+01:00"
    }
