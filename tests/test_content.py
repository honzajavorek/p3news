import pytest
from bs4 import BeautifulSoup

from p3news.content import extract_content
from p3news.sources import aktualne, drbna, mestemnakole, praha3, zdopravy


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
            "fotografií",
        ),
        (
            "zdopravy",
            zdopravy,
            "Linky se až na jednu výjimku vracejí",
            None,
            "Putování městskou džunglí",
        ),
        (
            "drbna",
            drbna,
            "Laserový paprsek, který září z vrcholu",
            "riziko i pro noční hmyz.",
            "Jak hodnotíte",
        ),
        (
            "drbna",
            drbna,
            "Laserový paprsek, který září z vrcholu",
            None,
            "Mohutný laserový paprsek naštval",
        ),
        (
            "drbna-poll",
            drbna,
            "Vánoce se blíží a Pražská Drbna",
            None,
            "Související článek",
        ),
        (
            "mestemnakole",
            mestemnakole,
            "Po více než dvou letech stavebních prací",
            "málo pravděpodobné.",
            "Podpořte nás",
        ),
        (
            "aktualne",
            aktualne,
            "Futuristicky působící vysílač",
            "knize Žižkovská věž.",
            "Nejnovější články",
        ),
        (
            "aktualne-lead",
            aktualne,
            "Sláva žižkovských štrúdlů",
            "strudl-zizkov.cz",
            "preferovaný zdroj",
        ),
    ],
)
def test_extract_content(read_fixture, name, source, lead, ending, junk):
    content = extract_content(read_fixture(f"articles/{name}.html"), source.DROP)
    text = BeautifulSoup(content.text, "html.parser").get_text().strip()

    assert content.lead.startswith(lead)
    assert lead not in text
    assert "<h1" not in content.text
    assert junk not in text
    if ending:
        assert text.endswith(ending)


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


def test_scripts_and_attributes_are_removed():
    content = extract_content(
        create_page(
            f"<p>{SENTENCES}</p>"
            f'<p class="x" style="color: red" onclick="alert(1)">{OTHER_SENTENCES}'
            ' <a href="javascript:alert(2)">Více informací</a></p>'
            "<script>alert(3)</script>"
        ),
        [],
    )

    assert "Více informací" in content.text
    for junk in ["<script", "onclick", "style", "class", "<a", "javascript", "alert"]:
        assert junk not in content.text


def test_web_link_is_kept():
    content = extract_content(
        create_page(
            f"<p>{SENTENCES}</p>"
            f'<p>{OTHER_SENTENCES} <a href="https://example.com/x">Odkaz</a></p>'
        ),
        [],
    )

    assert '<a href="https://example.com/x">Odkaz</a>' in content.text


def test_unknown_tag_is_unwrapped():
    content = extract_content(
        create_page(
            f"<p>{SENTENCES}</p>"
            f'<p>{OTHER_SENTENCES} <a&nbsp; href="https://example.com">Text</a></p>'
        ),
        [],
    )

    assert "Text" in content.text
    assert "href" not in content.text
    assert "<a" not in content.text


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
