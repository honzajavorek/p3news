from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import feedparser
import httpx2
import pytest
from click.testing import CliRunner
from pydantic import TypeAdapter

from p3news import cli
from p3news.models import Article
from p3news.web import create_client


def create_source(
    url: str, articles: list[Article], max_age: timedelta | None = None
) -> SimpleNamespace:
    return SimpleNamespace(
        URLS=[url], MAX_AGE=max_age, parse=lambda content, today: articles
    )


@pytest.fixture
def build(tmp_path, monkeypatch):
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(404 if request.url.host == "down.example" else 200)

    client = create_client(httpx2.MockTransport(handler))
    monkeypatch.setattr(cli, "create_client", lambda: client)

    def run(sources: dict):
        monkeypatch.setattr(cli, "SOURCES", sources)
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
    assert TypeAdapter(list[Article]).validate_json(articles_path.read_bytes()) == [
        article
    ]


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
