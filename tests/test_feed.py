from datetime import UTC, datetime

import feedparser

from p3news.feed import build_feed
from p3news.models import EnclosedImage


def test_newest_article_is_first(create_story):
    articles = [create_story("a", 1), create_story("c", 3), create_story("b", 2)]

    feed = feedparser.parse(build_feed(articles, {}))

    assert [entry.title for entry in feed.entries] == ["Title c", "Title b", "Title a"]


def test_updated_dates_come_from_articles(create_story):
    articles = [create_story("a", 1), create_story("b", 2)]

    feed = feedparser.parse(build_feed(articles, {}))

    assert [entry.updated for entry in feed.entries] == [
        "2026-12-02T00:00:00+00:00",
        "2026-12-01T00:00:00+00:00",
    ]
    assert feed.feed.updated == "2026-12-02T00:00:00+00:00"


def test_entry(create_story):
    article = create_story(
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


def test_feed_links_website(create_story):
    feed = feedparser.parse(build_feed([create_story()], {})).feed

    assert feed.link == "https://honzajavorek.github.io/p3news/"
