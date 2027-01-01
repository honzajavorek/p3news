import json
from datetime import date, datetime, timedelta
from io import BytesIO

import feedparser
import httpx2
import pytest
from bs4 import BeautifulSoup
from click.testing import CliRunner
from PIL import Image

from p3news import cli
from p3news.dates import PRAGUE
from p3news.pages import article_path, page_picture_path
from p3news.sources import munipolis
from p3news.web import create_client


BOARD = "https://praha3.munipolis.cz"
IMAGE = "https://timeline-storage.munipolis.com/images/timeline/3209/2/1.jpg"
TODAY = date(2026, 12, 30)


def test_munipolis_is_disabled():
    assert munipolis not in cli.SOURCES.values()


def post(number=1, **changes):
    return {
        "id": number,
        "type": "news",
        "account": {"data": {"id": 2484}},
        "shareUrl": f"{BOARD}/timeline/{number}",
        "title": " Nová zastávka ",
        "publishAt": "2026-12-30 13:08:35",
        "descriptionHtml": (
            "<p><span>Vážení sousedé,&nbsp;</span></p>"
            "<p>Tramvaje jezdí <strong>od pondělí</strong>.</p>"
            '<p onclick="run()">Podrobnosti na <a href="https://dpp.cz/">DPP</a>.'
            '<a href="javascript:run()">Jízdní řád</a><script>run()</script></p>'
        ),
        "image": {},
    } | changes


def client_for(posts, status=200):
    def handler(request):
        if str(request.url) == f"{BOARD}/mr-api-token":
            assert request.method == "GET"
            assert "Authorization" not in request.headers
            return httpx2.Response(200, json={"token": "guest-token"})
        if str(request.url) == "https://api.munipolis.com/api/timeline":
            assert request.method == "POST"
            assert request.headers["Authorization"] == "Bearer guest-token"
            assert request.headers["X-HTTP-METHOD-OVERRIDE"] == "GET"
            assert request.headers["pagination"] == "cursor"
            assert json.loads(request.content) == {
                "filter": {"types": ["news"], "accountIds": [2484]},
                "include": ["account", "files", "images"],
                "order": ["-publishAt"],
                "cursor": None,
                "perPage": 50,
                "includeExpiredPosts": False,
            }
            return httpx2.Response(status, json={"data": posts})
        assert "Authorization" not in request.headers
        if str(request.url) == IMAGE:
            buffer = BytesIO()
            Image.new("RGB", (50, 30)).save(buffer, "JPEG")
            return httpx2.Response(
                200, content=buffer.getvalue(), headers={"Content-Type": "image/jpeg"}
            )
        raise AssertionError(f"Unexpected request to {request.url}")

    return create_client(httpx2.MockTransport(handler))


def fetch(posts):
    with client_for(posts) as client:
        return cli.fetch_articles(client, munipolis, TODAY, 0)


def test_fetches_current_news_in_prague_time():
    [article] = fetch(
        [
            post(publishAt="2026-11-30 23:59:59"),
            post(2, publishAt="2026-11-29 23:59:59"),
        ]
    )

    assert article.url == f"{BOARD}/timeline/1"
    assert article.title == "Nová zastávka"
    assert article.published_at == datetime(2026, 11, 30, 23, 59, 59, tzinfo=PRAGUE)
    assert article.image_url is None


@pytest.mark.parametrize(
    "changes",
    [
        {"type": "event"},
        {"account": {"data": {"id": 42}}},
        {"shareUrl": "https://example.com/timeline/1"},
        {"shareUrl": f"{BOARD}/timeline/2"},
        {"id": "1"},
        {"image": None},
        {"image": {"data": {}}},
        {"image": {"data": {"path": ""}}},
        {"image": {"data": {"path": "javascript:run()"}}},
    ],
)
def test_unexpected_post_fails_the_source(changes):
    with pytest.raises(ValueError):
        fetch([post(**changes)])


@pytest.mark.parametrize("failing_path", ["/mr-api-token", "/api/timeline"])
def test_refused_request_is_retried_with_fresh_token(failing_path):
    requests = []

    def handler(request):
        path = request.url.path
        requests.append((path, request.headers.get("Authorization")))
        if path == failing_path and [p for p, _ in requests].count(path) == 1:
            return httpx2.Response(403)
        if path == "/mr-api-token":
            return httpx2.Response(200, json={"token": f"token-{len(requests)}"})
        return httpx2.Response(200, json={"data": [post()]})

    with create_client(httpx2.MockTransport(handler)) as client:
        [article] = cli.fetch_articles(client, cli.SOURCES["munipolis"], TODAY, 0)

    assert article.url == f"{BOARD}/timeline/1"
    *_, (token_path, _), (timeline_path, authorization) = requests
    assert (token_path, timeline_path) == ("/mr-api-token", "/api/timeline")
    assert authorization == f"Bearer token-{len(requests) - 1}"


def build(tmp_path, monkeypatch, posts, status=200):
    monkeypatch.setattr(cli, "create_client", lambda: client_for(posts, status))
    monkeypatch.setattr(cli, "SOURCES", {"munipolis": munipolis})
    monkeypatch.setattr(cli, "CALENDARS", {})
    feed = tmp_path / "site" / "feed.xml"
    queue = tmp_path / "articles.json"
    today = datetime.now(PRAGUE)
    for item in posts:
        item["publishAt"] = (today - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    result = CliRunner().invoke(
        cli.main, ["build", "-o", str(feed), "-a", str(queue), "--wait", "0"]
    )
    return result, feed, queue


def test_build_uses_inline_text_and_picture(tmp_path, monkeypatch):
    result, feed, queue = build(
        tmp_path, monkeypatch, [post(image={"data": {"path": IMAGE}})]
    )

    assert result.exit_code == 0, result.output
    [entry] = feedparser.parse(feed.read_bytes()).entries
    assert entry.link == f"{BOARD}/timeline/1"
    assert entry.summary == "Tramvaje jezdí od pondělí."
    assert entry.enclosures[0].href == IMAGE
    [story] = cli.STORIES.validate_json(queue.read_bytes())
    [article] = cli.ARTICLES.validate_json(queue.read_bytes())
    assert article.url == entry.link
    assert article.image_url == IMAGE
    assert "guest-token" not in queue.read_text()
    assert {"html", "lead_html"}.isdisjoint(json.loads(queue.read_text())[0])
    assert (feed.parent / page_picture_path(story)).is_file()
    page = (feed.parent / article_path(story)).read_text()
    assert page.count(entry.summary) == 1
    assert "Vážení sousedé" not in page
    assert "run()" not in page
    assert "javascript:" not in page
    assert '<a href="https://dpp.cz/">DPP</a>' in page
    assert "Nová zastávka" in (feed.parent / "index.html").read_text()


@pytest.mark.parametrize(
    "greeting",
    [
        "Milí sousedé, ",
        "Vážení sousedé,<br>",
        "<strong>Vážení sousedé,</strong> ",
        "Vážení <strong>sousedé,</strong> ",
    ],
)
def test_keeps_link_in_first_paragraph(tmp_path, monkeypatch, greeting):
    html = f'<p>{greeting}<a href="https://example.com/">otevíráme</a> školu DPP.</p>'
    result, feed, queue = build(tmp_path, monkeypatch, [post(descriptionHtml=html)])

    assert result.exit_code == 0, result.output
    [story] = cli.STORIES.validate_json(queue.read_bytes())
    assert story.lead == "Otevíráme školu DPP."
    page = BeautifulSoup((feed.parent / article_path(story)).read_text(), "html.parser")
    assert page.find("a", href="https://example.com/").text == "Otevíráme"
    assert page.get_text().count(story.lead) == 1
    assert "sousedé" not in page.get_text()


def test_capitalizes_after_separate_greeting(tmp_path, monkeypatch):
    html = "<p>Vážení sousedé,</p><p>žádáme vás o pomoc s DPP.</p>"
    result, feed, _ = build(tmp_path, monkeypatch, [post(descriptionHtml=html)])

    assert result.exit_code == 0, result.output
    [entry] = feedparser.parse(feed.read_bytes()).entries
    assert entry.summary == "Žádáme vás o pomoc s DPP."


def test_broken_body_only_loses_one_article(tmp_path, monkeypatch):
    result, feed, _ = build(
        tmp_path, monkeypatch, [post(descriptionHtml="<p></p>"), post(2)]
    )

    assert result.exit_code == 1
    assert f"Failed articles: {BOARD}/timeline/1" in result.output
    [entry] = feedparser.parse(feed.read_bytes()).entries
    assert entry.link == f"{BOARD}/timeline/2"
    assert not entry.enclosures


def test_failed_timeline_is_reported_without_token(tmp_path, monkeypatch, caplog):
    result, feed, _ = build(tmp_path, monkeypatch, [], status=403)

    assert result.exit_code == 1
    assert "Failed sources: munipolis" in result.output
    assert "Retrying in" in caplog.text
    assert "403 Forbidden" in caplog.text
    assert "guest-token" not in caplog.text
    assert not feed.exists()
