import re
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest
from slugify import slugify

from p3news.sources import (
    SOURCES,
    aktualne,
    drbna,
    mestemnakole,
    novatrojka,
    praha3,
    prahain,
    zdopravy,
)


TODAY = date(2026, 12, 25)


def test_praha3(read_fixture):
    articles = praha3.parse(read_fixture("praha3.html"), TODAY)

    assert len(articles) == 4
    assert articles[0].title == (
        "Popeláři v Praze budou pracovat i\xa0během Vánoc."
        " Svoz tříděného odpadu místy posílí"
    )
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


def test_praha3_opinion_pieces_have_author_in_lead(read_fixture):
    html = read_fixture("praha3.html").replace(
        b"/zpravy/popelari", b"/zpravy/nazory-zastupitelu/popelari"
    )

    articles = praha3.parse(html, TODAY)

    assert [article.author_in_lead for article in articles] == [True] + [False] * 3


def test_zdopravy_keeps_only_praha3_articles(read_fixture):
    articles = zdopravy.parse(read_fixture("zdopravy.xml"), TODAY)

    assert len(articles) == 1
    assert articles[0].url == (
        "https://zdopravy.cz/dustojne-zastavky-ukaznena-auta-na-zizkove-konci"
        "-posledni-letosni-velka-modernizace-tramvajove-trati-312525/"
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
    assert articles[3].url == (
        "https://www.nova-trojka.cz/index.php/2026/10/06/smyslozem-svet-pod-lupou/"
    )
    assert articles[3].tags == ["Nová Trojka", "rodina"]
    assert articles[3].published_at.date() == date(2026, 10, 6)


def test_novatrojka_is_disabled():
    assert novatrojka not in SOURCES.values()


def test_mestemnakole(read_fixture):
    articles = mestemnakole.parse(read_fixture("mestemnakole.html"), TODAY)

    article = articles[1]
    assert article.title == (
        "Rekonstrukce náměstí Jiřího z Poděbrad je hotová. Co přinesla cyklodopravě?"
    )
    assert article.url == (
        "https://mestemnakole.cz/2026/06/rekonstrukce-namesti-jiriho-z-podebrad"
        "-je-hotova-co-prinesla-cyklodoprave/"
    )
    assert article.image_url == (
        "https://mestemnakole.cz/app/uploads/2026/06/MNK_MSn_nam_Jiriho_z_Podebrad"
        "_2026_namesti_dlazba_sdilne_zona_CKO_11-780x585-c-default.jpeg"
    )
    assert article.tags == ["Hodnocení infrastruktury", "Praha"]
    assert article.published_at == datetime(
        2026, 6, 23, tzinfo=ZoneInfo("Europe/Prague")
    )


def test_mestemnakole_article_without_image(read_fixture):
    html = re.sub(rb"<img[^>]+>", b"", read_fixture("mestemnakole.html"))

    articles = mestemnakole.parse(html, TODAY)

    assert articles[1].image_url is None


def test_mestemnakole_unknown_month_is_an_error(read_fixture):
    html = read_fixture("mestemnakole.html").replace("června".encode(), b"June")

    with pytest.raises(KeyError, match="June"):
        mestemnakole.parse(html, TODAY)


def test_drbna(read_fixture):
    articles = drbna.parse(read_fixture("drbna.html"), TODAY)

    assert articles[0].title == "Paprsek Žižkovské věže po kritice přes svátky vypnou"
    assert articles[0].url == (
        "https://prazska.drbna.cz/spolecnost/909409-paprsek-zizkovske-veze"
        "-po-kritice-pres-svatky-vypnou.html"
    )
    assert articles[0].image_url == (
        "https://prazska.drbna.cz/t/w960/uploads/2026/12/64d63dbfbcde418c.jpg.webp"
    )
    assert articles[0].tags == ["Společnost"]
    assert articles[0].published_at == datetime(
        2026, 12, 24, tzinfo=ZoneInfo("Europe/Prague")
    )


def test_drbna_leaves_articles_without_date_for_later(read_fixture):
    html = read_fixture("drbna.html")

    assert "před 4\xa0h".encode() in html
    assert [article.published_at.day for article in drbna.parse(html, TODAY)] == [
        24,
        23,
        17,
    ]


@pytest.mark.parametrize("text", ["včera", "před 3 dny"])
def test_drbna_unknown_date_is_an_error(read_fixture, text):
    html = read_fixture("drbna.html").replace(b"24. 12. 2026", text.encode())

    with pytest.raises(ValueError, match=text):
        drbna.parse(html, TODAY)


def test_aktualne(read_fixture):
    articles = aktualne.parse(read_fixture("aktualne.html"), TODAY)

    article = articles[2]
    assert article.title == (
        'Mlátili se tu pálkami a děsili místní. Nyní "divočina" na Žižkově'
        " definitivně končí"
    )
    assert article.lead.startswith("Léta platil klub Orion za místo")
    assert article.url == (
        "https://zpravy.aktualne.cz/domaci/klub-orion-skoncil-budou-tam-byty"
        "/r~95103362d96811efb689ac1f6b220ee8/"
    )
    assert article.tags == []
    assert article.published_at == datetime(
        2025, 1, 23, tzinfo=ZoneInfo("Europe/Prague")
    )


def test_aktualne_completes_links_without_protocol(read_fixture):
    articles = aktualne.parse(read_fixture("aktualne.html"), TODAY)

    assert articles[0].url.startswith("https://magazin.aktualne.cz/zizkovska-legenda")


def test_aktualne_takes_large_image(read_fixture):
    articles = aktualne.parse(read_fixture("aktualne.html"), TODAY)

    assert articles[0].image_url == (
        "https://media.eco-files.cz/economia/production/files/2026/07/30/07/44/22"
        "/e11c6ea0-0832-4d20-bba6-6adff3944d57/_DR_9702 kopie.jpg"
    )


def test_aktualne_gallery_has_no_lead(read_fixture):
    articles = aktualne.parse(read_fixture("aktualne.html"), TODAY)

    assert articles[1].title.startswith("Na drahé zákusky si nepotrpí")
    assert articles[1].lead is None


def test_aktualne_article_without_lead_is_an_error(read_fixture):
    html = read_fixture("aktualne.html").replace(b"__perex", b"__renamed")

    with pytest.raises(AttributeError):
        aktualne.parse(html, TODAY)


def test_prahain(read_fixture):
    articles = prahain.parse(read_fixture("prahain.html"), TODAY)

    article = articles[1]
    assert article.title == (
        "Dvanáct stánků, žádný nával. Adventní Jiřák budí rozporuplné reakce"
    )
    assert article.url == (
        "https://www.prahain.cz/zivot-v-praze/dvanact-stanku-zadny-naval-adventni"
        "-jirak-budi-rozporuplne-reakce-29571.html"
    )
    assert article.tags == ["Život v Praze"]
    assert article.published_at == datetime(
        2026, 12, 4, 11, 11, tzinfo=ZoneInfo("Europe/Prague")
    )


def test_prahain_includes_main_article_but_not_sidebar(read_fixture):
    html = read_fixture("prahain.html")

    assert "Zákaz nočního prodeje alkoholu".encode() in html
    assert [
        article.url.rsplit("-", 1)[1] for article in prahain.parse(html, TODAY)
    ] == ["29637.html", "29571.html", "29528.html", "29478.html"]


def test_prahain_takes_large_images(read_fixture):
    articles = prahain.parse(read_fixture("prahain.html"), TODAY)

    assert [article.image_url for article in articles[:2]] == [
        "https://www.prahain.cz/images/theme/20240723175704_tram_2.jpg",
        "https://www.prahain.cz/images/theme/20261203154751_trhy-na-jiraku.jpg",
    ]


def test_prahain_article_published_today(read_fixture):
    html = read_fixture("prahain.html").replace(b"12. 12. 2026", b"dnes")

    assert prahain.parse(html, TODAY)[0].published_at == datetime(
        2026, 12, 25, 18, 49, tzinfo=ZoneInfo("Europe/Prague")
    )


def test_prahain_unknown_date_is_an_error(read_fixture):
    html = read_fixture("prahain.html").replace(b"12. 12. 2026", "včera".encode())

    with pytest.raises(ValueError, match="včera"):
        prahain.parse(html, TODAY)


def test_slugs_of_sources_work_in_urls():
    assert [slugify(slug) for slug in SOURCES] == list(SOURCES)


@pytest.mark.parametrize(
    "source",
    [aktualne, drbna, mestemnakole, novatrojka, praha3, prahain, zdopravy],
)
def test_page_without_articles_is_an_error(source):
    with pytest.raises(ValueError, match="No articles"):
        source.parse(b"<html><body>Maintenance</body></html>", TODAY)
