from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest

from p3news.sources import novatrojka, praha3, zdopravy


TODAY = date(2026, 12, 25)


def test_praha3(read_fixture):
    articles = praha3.parse(read_fixture("praha3.html"), TODAY)

    assert len(articles) == 4
    assert articles[0].title == (
        "Popeláři v Praze budou pracovat i\xa0během Vánoc."
        " Svoz tříděného odpadu místy posílí"
    )
    assert articles[0].lead.startswith("Pražské služby zajistí ve spolupráci")
    assert articles[0].url == (
        "https://www.praha3.cz/aktualne-z-trojky/zpravy/popelari-v-praze-budou"
        "-pracovat-i-behem-vanoc-svoz-trideneho-odpadu-misty-posili-n847190.htm"
    )
    assert articles[0].image_url == (
        "https://www.praha3.cz/getFile/id:847192/type:medium/Tříděný odpad.jpg"
    )
    assert articles[0].tags == ["Aktuality"]
    assert articles[0].published_at == datetime(
        2026, 12, 21, tzinfo=ZoneInfo("Europe/Prague")
    )


def test_praha3_article_published_today(read_fixture):
    html = read_fixture("praha3.html").replace(b"21. 12. 2026", b"Dnes")

    assert praha3.parse(html, TODAY)[0].published_at == datetime(
        2026, 12, 25, tzinfo=ZoneInfo("Europe/Prague")
    )


def test_zdopravy_keeps_only_praha3_articles(read_fixture):
    articles = zdopravy.parse(read_fixture("zdopravy.xml"), TODAY)

    assert len(articles) == 1
    assert articles[0].url == (
        "https://zdopravy.cz/dustojne-zastavky-ukaznena-auta-na-zizkove-konci"
        "-posledni-letosni-velka-modernizace-tramvajove-trati-312525/"
    )
    assert articles[0].lead == (
        "Linky se až na jednu výjimku vracejí do svých původních tras."
    )
    assert articles[0].published_at == datetime(2026, 12, 18, 11, 15, 44, tzinfo=UTC)


def test_zdopravy_drops_internal_tag(read_fixture):
    assert zdopravy.parse(read_fixture("zdopravy.xml"), TODAY)[0].tags == [
        "Město",
        "Biskupcova",
        "dpp",
        "Jana Želivského",
        "modernizace tramvajových tratí",
        "Praha 3",
    ]


def test_novatrojka(read_fixture):
    articles = novatrojka.parse(read_fixture("novatrojka.xml"), TODAY)

    assert len(articles) == 4
    assert articles[3].title == "Smyslozem aneb Svět pod lupou – 22. ledna"
    assert articles[3].lead == (
        "Přijďte s námi prožít báječné odpoledne na planetě Smyslozemi!"
    )
    assert articles[3].url == (
        "https://www.nova-trojka.cz/index.php/2026/10/06/smyslozem-svet-pod-lupou/"
    )
    assert articles[3].tags == ["Nová Trojka", "rodina"]
    assert articles[3].published_at.date() == date(2026, 10, 6)


def test_novatrojka_skips_empty_paragraphs(read_fixture):
    articles = novatrojka.parse(read_fixture("novatrojka.xml"), TODAY)

    assert all(article.lead for article in articles)


@pytest.mark.parametrize("source", [novatrojka, praha3, zdopravy])
def test_page_without_articles_is_an_error(source):
    with pytest.raises(ValueError, match="No articles"):
        source.parse(b"<html><body>Maintenance</body></html>", TODAY)
