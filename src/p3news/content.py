import copy
import re
from collections.abc import Sequence
from typing import NamedTuple

import trafilatura
from bs4 import BeautifulSoup, NavigableString, Tag
from bs4.element import PreformattedString
from lxml.html import HtmlElement


# Table cells aren't here, dropping an empty one would shift the columns
BLOCKS = ["p", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "table", "tr"]
BLOCKS += ["blockquote"]

KEPT_TAGS = frozenset(BLOCKS + ["td", "th", "strong", "b", "em", "i", "br", "a"])

AUTHOR_LEAD = re.compile(
    r"(?P<name>[\w-]+( [\w-]+)+) \([^()]+\)"
    r"(?:, (?:"
    r"(?:koaliční|opoziční) zastupitel(?:ka)?"
    r"|starosta|starostka"
    r"|radní(?: pro kulturu)?"
    r"|místostarosta(?: pro školství| pro územní rozvoj a sport)?"
    r"|místostarostka(?: pro sociální záležitosti a zdravotnictví)?"
    r"))?"
)


class Content(NamedTuple):
    lead: str
    text: str
    lead_html: str | None = None


def extract_content(
    page: bytes, drop: Sequence[str], lead: str | None = None
) -> Content:
    """Extract the lead as plain text and the rest of the article as simple HTML"""
    tree = trafilatura.load_html(page)
    if tree is None:
        raise ValueError("No text on the page")
    html = trafilatura.extract(
        wrap_in_article(tree),
        output_format="html",
        include_comments=False,
        include_formatting=True,
        include_links=True,
        prune_xpath=list(drop),
    )
    if html is None:
        raise ValueError("No text on the page")
    text = clean(remove_title(BeautifulSoup(html, "html.parser").body))

    first = next(iter(text.contents), None)
    paragraph = first if isinstance(first, Tag) and first.name == "p" else None
    if lead is None:
        if paragraph is None:
            raise ValueError(f"The text doesn't start with a paragraph: {first}")
        lead = get_plain_text(paragraph)
        paragraph.decompose()
    elif paragraph and get_plain_text(paragraph) == " ".join(lead.split()):
        paragraph.decompose()
    return Content(lead=lead, text=text.decode().strip())


def wrap_in_article(tree: HtmlElement) -> HtmlElement:
    """Mark the body as the article if the page doesn't say where its content is"""
    # Without it trafilatura only salvages paragraphs and headings get lost
    body = tree.find("body")
    if body is not None and not tree.xpath("//article | //main"):
        article = body.makeelement("article")
        article.extend(list(body))
        body.append(article)
    return tree


def remove_title(body: Tag) -> list[Tag]:
    """Return elements of the body without the title and what precedes it"""
    elements = []
    for node in body.contents:
        if isinstance(node, Tag):
            elements.append(node)
        elif isinstance(node, NavigableString) and node.strip():
            raise ValueError(f"Text outside of any element: {node.strip()}")

    positions = [i for i, element in enumerate(elements) if element.name == "h1"]
    if len(body.find_all("h1")) != len(positions) or positions not in ([], [0], [1]):
        raise ValueError("Unexpected <h1> in the text")
    return elements[positions[0] + 1 :] if positions else elements


def clean(elements: list[Tag]) -> BeautifulSoup:
    """Keep only simple HTML which is safe to publish"""
    text = BeautifulSoup("", "html.parser")
    text.extend(elements)

    for tag in text(["script", "style"]):
        tag.decompose()
    # Comments, CDATA and the like are written out unescaped
    for node in text.find_all(string=lambda s: isinstance(s, PreformattedString)):
        node.extract()
    for tag in text.find_all(True):
        href = tag.get("href", "")
        if tag.name == "a" and href.startswith(("http://", "https://")):
            tag.attrs = {"href": href}
        elif tag.name in KEPT_TAGS - {"a"}:
            tag.attrs = {}
        else:
            tag.unwrap()
    # From the end, so that children go before their parents
    for tag in reversed(text.find_all(BLOCKS)):
        if not tag.get_text(strip=True):
            tag.decompose()

    if not text.get_text(strip=True):
        raise ValueError("No text on the page")
    return text


def get_text(element: Tag) -> str:
    return " ".join(element.get_text().split())


def get_plain_text(element: Tag) -> str:
    element = copy.copy(element)
    for line_break in element("br"):
        line_break.replace_with(" ")
    return get_text(element)


def parse_author(lead: str) -> str:
    """Parse the name from a lead like 'Jana Valová (Strana zelených)'"""
    match = AUTHOR_LEAD.fullmatch(lead)
    if match is None or not all(word.istitle() for word in match["name"].split()):
        raise ValueError(f"Unexpected author: {lead}")
    return match["name"]
