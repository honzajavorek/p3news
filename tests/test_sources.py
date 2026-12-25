import re
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest

from p3news.sources import (
    aktualne,
    drbna,
    mestemnakole,
    novatrojka,
    praha3,
    ulita,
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


def test_mestemnakole(read_fixture):
    articles = mestemnakole.parse(read_fixture("mestemnakole.html"), TODAY)

    article = articles[1]
    assert article.title == (
        "Rekonstrukce náměstí Jiřího z Poděbrad je hotová. Co přinesla cyklodopravě?"
    )
    assert article.lead.startswith("Po více než dvou letech stavebních prací")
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
    assert articles[0].lead.startswith("Laserový paprsek, který září z vrcholu")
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
    assert articles[1].lead == ""


def test_aktualne_article_without_lead_is_an_error(read_fixture):
    html = read_fixture("aktualne.html").replace(b"__perex", b"__renamed")

    with pytest.raises(AttributeError):
        aktualne.parse(html, TODAY)


def test_ulita(read_fixture):
    articles = ulita.parse(read_fixture("ulita.html"), TODAY)

    assert len(articles) == 3
    assert articles[1].title == "Karneval pohádek"
    assert articles[1].lead.startswith("K únoru patří Karneval v Ulitě")
    assert articles[1].url == (
        "https://www.ulita.cz/hlavni-udalosti/574-karneval-pohadek"
    )
    assert articles[1].image_url == (
        "https://ulita.iddm.cz/admin/pictures/galleries/thumbs/1276690119.jpg"
    )
    assert articles[1].tags == ["Ulita", "děti"]
    assert articles[1].published_at == datetime(
        2026, 12, 25, tzinfo=ZoneInfo("Europe/Prague")
    )


def test_ulita_joins_lines_of_lead(read_fixture):
    articles = ulita.parse(read_fixture("ulita.html"), TODAY)

    assert articles[2].lead.startswith(
        "Staňte se součástí Hasičárny Hasičárna je místo pro pohyb"
    )


@pytest.mark.parametrize(
    "source", [aktualne, drbna, mestemnakole, novatrojka, praha3, ulita, zdopravy]
)
def test_page_without_articles_is_an_error(source):
    with pytest.raises(ValueError, match="No articles"):
        source.parse(b"<html><body>Maintenance</body></html>", TODAY)
