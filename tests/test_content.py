import pytest
from bs4 import BeautifulSoup

from p3news.content import clean, extract_content, parse_author
from p3news.sources import aktualne, drbna, mestemnakole, praha3, prahain, zdopravy


SENTENCES = (
    "Městská část Praha 3 dnes oznámila, že začne opravovat chodníky na Žižkově. "
    "Práce potrvají několik měsíců a dotknou se mnoha obyvatel z okolních ulic. "
    "Radnice proto prosí o trpělivost a doporučuje sledovat aktuální informace."
)

OTHER_SENTENCES = (
    "Tramvajové linky budou po dobu stavby jezdit po odklonových trasách. "
    "Dopravní podnik zavede také náhradní autobusovou dopravu pro cestující. "
    "Zastávky se přesunou o několik desítek metrů dál od křižovatky."
)


def create_page(body: str) -> bytes:
    return f"<html><body><article>{body}</article></body></html>".encode()


@pytest.mark.parametrize(
    ("name", "source", "lead", "ending", "junk"),
    [
        (
            "praha3-gallery",
            praha3,
            "Palác Akropolis hostil 5. prosince",
            "nadílku nedostaly.“",
            ("fotografií",),
        ),
        (
            "zdopravy",
            zdopravy,
            "Linky se až na jednu výjimku vracejí",
            "od 4. 1. 2027).",
            ("Putování městskou džunglí", "komentářů"),
        ),
        (
            "drbna",
            drbna,
            "Laserový paprsek, který září z vrcholu",
            "riziko i pro noční hmyz.",
            ("Jak hodnotíte", "Mohutný laserový paprsek naštval"),
        ),
        (
            "drbna-poll",
            drbna,
            "Vánoce se blíží a Pražská Drbna",
            None,
            ("Související článek",),
        ),
        (
            "mestemnakole",
            mestemnakole,
            "Po více než dvou letech stavebních prací",
            "málo pravděpodobné.",
            ("Podpořte nás",),
        ),
        (
            "aktualne",
            aktualne,
            "Futuristicky působící vysílač",
            "knize Žižkovská věž.",
            (),
        ),
        (
            "aktualne-lead",
            aktualne,
            "Sláva žižkovských štrúdlů",
            "strudl-zizkov.cz",
            ("preferovaný zdroj", "Nejnovější články", "Video:"),
        ),
        (
            "prahain-gallery",
            prahain,
            "Na Kostnickém náměstí v Praze 3",
            "současné umění do pražských ulic.",
            ("min. čtení", "foto:", "čtěte", "Jeho barva budí emoce"),
        ),
        (
            "prahain-related",
            prahain,
            "Veřejnosti se po více než dvou letech",
            "už více než dvacet let.",
            ("Psali jsme", "Vypadá jako parkoviště", "Nejčtenější"),
        ),
        (
            "prahain-short",
            prahain,
            "Všechny záchranné složky",
            None,
            ("min. čtení", "foto:", "Tagy", "Speciály", "Nejnovější články"),
        ),
    ],
)
def test_extract_content(read_fixture, name, source, lead, ending, junk):
    content = extract_content(read_fixture(f"articles/{name}.html"), source.DROP)
    text = BeautifulSoup(content.text, "html.parser").get_text().strip()

    assert content.lead.startswith(lead)
    assert lead not in text
    assert "<h1" not in content.text
    for unwanted in junk:
        assert unwanted not in text
    if ending:
        assert text.endswith(ending)


def test_headings_survive_on_page_without_article_element(read_fixture):
    content = extract_content(
        read_fixture("articles/mestemnakole.html"), mestemnakole.DROP
    )
    soup = BeautifulSoup(content.text, "html.parser")

    assert [heading.get_text().strip() for heading in soup("h3")] == [
        "Severní část zůstává průjezdná pro kola",
        'Kompromisní „řezaná" dlažba',
        "Přibyly stojany, u metra ale zatím chybí",
        "Na proměnu Vinohradské se stále čeká",
    ]


def test_aktualne_advert_labels_are_dropped():
    advert = '<div class="advert__name"><p>reklama</p></div>'
    page = create_page(f"<p>{SENTENCES}</p>{advert}<p>{OTHER_SENTENCES}</p>{advert}")

    content = extract_content(page, aktualne.DROP)

    assert "reklama" not in content.text
    assert OTHER_SENTENCES in content.text


def test_prahain_text_after_links_to_other_articles_is_kept():
    page = (
        '<html><body><div id="article">'
        f"<p>{SENTENCES}</p>"
        "<p><strong>Dále čtěte:</strong></p>"
        '<p><a href="../a-1.html">Jiný článek</a></p>'
        f'<p><a href="https://example.com">Dopravní podnik</a> {OTHER_SENTENCES}</p>'
        "</div></body></html>"
    ).encode()

    content = extract_content(page, prahain.DROP)

    assert "čtěte" not in content.text
    assert "Jiný článek" not in content.text
    assert OTHER_SENTENCES in content.text


def test_single_paragraph_is_lead(read_fixture):
    content = extract_content(read_fixture("articles/praha3-short.html"), praha3.DROP)

    assert content.lead.startswith("V sobotu 14. listopadu 2026")
    assert content.text == ""


def test_lead_from_listing_is_kept(read_fixture):
    content = extract_content(
        read_fixture("articles/aktualne.html"),
        aktualne.DROP,
        lead="Pražané mu přezdívali",
    )

    assert content.lead == "Pražané mu přezdívali"
    assert "Futuristicky působící vysílač" in content.text


def test_lead_from_listing_is_not_repeated(read_fixture):
    page = read_fixture("articles/aktualne-lead.html")
    content = extract_content(page, aktualne.DROP)

    assert extract_content(page, aktualne.DROP, lead=content.lead) == content


def clean_html(html: str) -> str:
    return clean(BeautifulSoup(html, "html.parser").find_all(recursive=False)).decode()


@pytest.mark.parametrize(
    ("html", "expected"),
    [
        ("<p>a<script>alert(1)</script></p><script>b</script>", "<p>a</p>"),
        ("<p>a<style>p {}</style></p>", "<p>a</p>"),
        ('<p class="x" onclick="alert(1)" style="color: red">a</p>', "<p>a</p>"),
        ('<p><iframe src="https://example.com">a</iframe></p>', "<p>a</p>"),
        ('<p><del datetime="2026">a</del></p>', "<p>a</p>"),
        ('<p><a href="javascript:alert(1)">a</a></p>', "<p>a</p>"),
        ('<p><a href="data:text/html,x">a</a></p>', "<p>a</p>"),
        ('<p><a href="/relative">a</a></p>', "<p>a</p>"),
        (
            '<p><a href="https://example.com" onclick="b()">a</a></p>',
            '<p><a href="https://example.com">a</a></p>',
        ),
        ("<p>a</p><p> <br/></p><h2></h2><ul><li> </li></ul>", "<p>a</p>"),
        ("<p>a<!-- <script>alert(1)</script> --></p>", "<p>a</p>"),
        ("<p>a<?php <script>alert(1)</script> ?></p>", "<p>aalert(1) ?&gt;</p>"),
        ("<p>a<![CDATA[<script>alert(1)</script>]]></p>", "<p>a</p>"),
        ("<p>a<!DOCTYPE html></p>", "<p>a</p>"),
        (
            (
                "<table><tr><th></th><th>a</th></tr><tr><td></td><td>b</td></tr>"
                "<tr><td></td><td></td></tr></table>"
            ),
            "<table><tr><th></th><th>a</th></tr><tr><td></td><td>b</td></tr></table>",
        ),
    ],
)
def test_clean(html, expected):
    assert clean_html(html) == expected


def test_clean_nothing_left_is_an_error():
    with pytest.raises(ValueError, match="No text"):
        clean_html("<p> </p><script>a</script>")


def test_structure_is_kept():
    content = extract_content(
        create_page(
            f"<p>{SENTENCES}</p>"
            "<h2>Harmonogram oprav chodníků</h2>"
            f"<p><strong>Důležité upozornění:</strong> {OTHER_SENTENCES}</p>"
            f"<ul><li>{SENTENCES}</li><li>{OTHER_SENTENCES}</li></ul>"
            "<table><tr><td>Seifertova ulice</td><td>březen až květen</td></tr>"
            "<tr><td>Koněvova ulice</td><td>červen až srpen</td></tr></table>"
        ),
        [],
    )

    for tag in ["<table>", "<ul>", "<h2>", "<strong>"]:
        assert tag in content.text


def test_page_without_text_is_an_error():
    with pytest.raises(ValueError, match="No text"):
        extract_content(b"<html><body></body></html>", [])


@pytest.mark.parametrize(
    ("lead", "author"),
    [
        ("Karel Vejvoda (TOP 09 + STAN s podporou ŽnS), radní", "Karel Vejvoda"),
        ("Michal Vronský (TOP 09 a STAN s podporou ŽnS), starosta", "Michal Vronský"),
        ("Vladislava Hujová (TOP 09), starostka", "Vladislava Hujová"),
        ("Filip Málek (Praha 3 sobě), místostarosta", "Filip Málek"),
        ("Nikol Kroužek (Piráti), místostarostka", "Nikol Kroužek"),
        ("Pavel Křeček (TOP 09+STAN. s pod. ŽnS), radní pro kulturu", "Pavel Křeček"),
        ("Filip Málek (Praha 3 sobě), místostarosta pro školství", "Filip Málek"),
        (
            "Pavel Dobeš (TOP 09 + STAN s podporou ŽnS), místostarosta pro územní rozvoj a sport",
            "Pavel Dobeš",
        ),
        (
            "Nikol Kroužek (Piráti), místostarostka pro sociální záležitosti a zdravotnictví",
            "Nikol Kroužek",
        ),
        ("Pavel Traub (ANO 2011), opoziční zastupitel", "Pavel Traub"),
        ("Jana Valová (Strana zelených), opoziční zastupitelka", "Jana Valová"),
        (
            "Max Špachta (TOP 09 + STAN s podporou ŽnS), koaliční zastupitel",
            "Max Špachta",
        ),
        (
            "Michal Papež (Společně pro Prahu 3 — ODS, Soukromníci)",
            "Michal Papež",
        ),
    ],
)
def test_parse_author(lead, author):
    assert parse_author(lead) == author


@pytest.mark.parametrize(
    "lead",
    [
        "Jana Valová",
        "Radnice opraví chodníky (a silnice)",
        "Jana Valová (Strana zelených), předsedkyně",
        "Pavel Křeček (TOP 09 a STAN), radní pro dopravu",
        "Nikol Kroužek (Piráti), místostarostka pro školství",
        "Jana Valová (Strana zelených) píše o chodnících",
    ],
)
def test_unknown_format_of_author_is_an_error(lead):
    with pytest.raises(ValueError, match="Unexpected author"):
        parse_author(lead)
