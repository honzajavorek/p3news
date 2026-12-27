import posixpath
import re
from datetime import date, datetime, time
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from p3news.events import Event
from p3news.pages import (
    article_path,
    czech_period,
    page_picture_path,
    picture_path,
    render_article,
    render_index,
)


def test_article_path(create_story):
    story = create_story(title="Požár na Žižkově", url="https://example.com/a")

    assert re.fullmatch(
        r"a/praha3/pozar-na-zizkove-[0-9a-f]{8}\.html", article_path(story)
    )


def test_article_path_differs_for_same_titles(create_story):
    first = create_story(title="Same", url="https://example.com/a")
    second = create_story(title="Same", url="https://example.com/b")

    assert article_path(first) != article_path(second)


def test_article_path_differs_for_sources(create_story):
    first = create_story(source_slug="praha3")
    second = create_story(source_slug="drbna")

    assert article_path(first) != article_path(second)


def test_article_path_of_long_title(create_story):
    story = create_story(title="x" * 500)

    assert len(article_path(story)) < 120


def test_picture_path(create_story):
    story = create_story(title="Požár na Žižkově")
    path = picture_path(story)

    assert re.fullmatch(r"images/pozar-na-zizkove-[0-9a-f]{8}\.webp", path)
    assert Path(path).stem == Path(article_path(story)).stem


def test_index_lists_newest_first(create_story):
    stories = [
        create_story("one", day=1),
        create_story("three", day=3),
        create_story("two", day=2),
    ]
    soup = BeautifulSoup(render_index(stories, []), "html.parser")

    items = soup.select("li")
    assert [item.select_one("a")["href"] for item in items] == [
        article_path(stories[1]),
        article_path(stories[2]),
        article_path(stories[0]),
    ]
    first = items[0]
    assert first.get_text(" ", strip=True).startswith("3. 12. 2026")
    assert first.select_one("a").get_text(strip=True) == "Title three"
    assert "Praha 3" in first.get_text()


def test_dates_are_in_prague_time(create_story):
    story = create_story(
        published_at=datetime.fromisoformat("2026-12-20T23:30:00+00:00")
    )
    soup = BeautifulSoup(render_index([story], []), "html.parser")

    assert "21. 12. 2026" in soup.get_text()


def test_article_page(create_story):
    story = create_story(image_url="https://example.com/a.jpg", picture_size=(800, 450))
    soup = BeautifulSoup(render_article(story), "html.parser")

    assert soup.select_one("h1").get_text(strip=True) == "Title a"
    assert "1. 12. 2026" in soup.get_text()
    assert "Lead a" in soup.get_text()
    [image] = soup.select("img")
    path = posixpath.join(posixpath.dirname(article_path(story)), image["src"])
    assert path == page_picture_path(story)
    assert (image["width"], image["height"]) == ("800", "450")
    assert "<p>Text a</p>" in render_article(story)
    source_link = soup.select_one(f'a[href="{story.url}"]')
    assert source_link.get_text(strip=True) == "Zdroj: Praha 3"
    assert soup.select_one('a[href="../../index.html"]') is not None


def test_article_without_image(create_story):
    soup = BeautifulSoup(render_article(create_story()), "html.parser")

    assert soup.select("img") == []


def test_article_without_text(create_story):
    html = render_article(create_story(text=""))

    assert "Lead a" in BeautifulSoup(html, "html.parser").get_text()


def test_titles_and_leads_are_escaped(create_story):
    story = create_story(title='<b>&"', lead='<b>&"')

    for html in (render_index([story], []), render_article(story)):
        soup = BeautifulSoup(html, "html.parser")
        assert soup.find("b") is None
        assert '<b>&"' in soup.get_text()


def test_pages_are_not_indexed(create_story):
    story = create_story()

    for html in (render_index([story], []), render_article(story)):
        soup = BeautifulSoup(html, "html.parser")
        assert soup.select_one('meta[name="robots"]')["content"] == (
            "noindex, nofollow"
        )
        assert soup.select_one("html")["lang"] == "cs"
        assert soup.select_one("meta[charset=utf-8]") is not None


def test_pages_link_stylesheet(create_story):
    story = create_story()
    pages = {
        "index.html": render_index([story], []),
        article_path(story): render_article(story),
    }

    for path, html in pages.items():
        [link] = BeautifulSoup(html, "html.parser").select("link[rel=stylesheet]")
        target = posixpath.join(posixpath.dirname(path), link["href"])
        assert posixpath.normpath(target) == "style.css"


def test_pages_have_no_inline_styles(create_story):
    story = create_story(picture_size=(800, 450))

    # Stylelint only sees the stylesheet
    for html in (render_index([story], [create_event()]), render_article(story)):
        assert BeautifulSoup(html, "html.parser").select("style, [style]") == []


def create_event(**kwargs) -> Event:
    defaults = {
        "title": "Jóga",
        "url": "https://example.com/joga",
        "starts_on": date(2027, 1, 5),
        "ends_on": date(2027, 1, 5),
        "source_name": "Ulita",
    }
    return Event(**(defaults | kwargs))


def test_index_has_sections(create_story):
    html = render_index([create_story()], [create_event(place="Hasičárna")])
    soup = BeautifulSoup(html, "html.parser")

    assert [heading.get_text() for heading in soup("h2")] == ["Zprávy", "Kalendář"]
    news, calendar = soup("ul")
    assert "Title a" in news.get_text()
    assert " ".join(calendar.get_text().split()) == (
        "5. 1. 2027 · Ulita Jóga Hasičárna"
    )
    assert calendar.a["href"] == "https://example.com/joga"


def test_index_event_without_place(create_story):
    html = render_index([create_story()], [create_event()])
    calendar = BeautifulSoup(html, "html.parser")("ul")[1]

    assert " ".join(calendar.get_text().split()) == "5. 1. 2027 · Ulita Jóga"


def test_index_lists_soonest_events_first(create_story):
    events = [
        create_event(title="later", starts_at=time(18)),
        create_event(title="sooner", starts_at=time(9)),
    ]
    html = render_index([create_story()], events)

    assert html.index("sooner") < html.index("later")


def test_index_escapes_events(create_story):
    html = render_index([create_story()], [create_event(title="<b>", place="<i>")])

    assert "&lt;b&gt;" in html
    assert "&lt;i&gt;" in html


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({}, "5. 1. 2027"),
        ({"starts_at": time(9, 5), "ends_at": time(11)}, "5. 1. 2027, 9:05–11:00"),
        ({"ends_on": date(2027, 1, 6)}, "5. 1. 2027 – 6. 1. 2027"),
        (
            {
                "ends_on": date(2027, 1, 6),
                "starts_at": time(18),
                "ends_at": time(9, 30),
            },
            "5. 1. 2027, 18:00 – 6. 1. 2027, 9:30",
        ),
    ],
)
def test_czech_period(kwargs, expected):
    assert czech_period(create_event(**kwargs)) == expected
