import json
from datetime import date, timedelta
from urllib.parse import urljoin

from bs4 import Tag

from p3news.models import Article
from p3news.sources.dates import prague_midnight
from p3news.sources.html import select_items


NAME = "Aktuálně.cz"

URLS = ["https://zpravy.aktualne.cz/stitky/zizkov/"]

MAX_AGE = timedelta(days=30)

DROP = [
    '//*[contains(@class, "e-web-aktualne-articles-timeline")]',
    '//*[contains(@class, "e-web-aktualne-articles-card")]',
    '//*[contains(@class, "e-web-aktualne-newsletters-box")]',
    '//*[contains(@class, "google-preferred-source-bar")]',
    '//*[contains(@class, "advert")]',
    # Headings of videos, which don't get to the text
    (
        "//h2[following-sibling::*[1]"
        '[.//*[contains(@class, "e-tiptap-node-contents-video")]]]'
    ),
]

METADATA_ATTRIBUTE = "data-e-data-layer-trigger-payload-value"


def parse(content: bytes, today: date) -> list[Article]:
    cards = select_items(content, ".e-web-aktualne-articles-cards__card")
    return [parse_article(card) for card in cards]


def parse_article(card: Tag) -> Article:
    metadata = json.loads(
        card.select_one(f"[{METADATA_ATTRIBUTE}]")[METADATA_ATTRIBUTE]
    )["item"]
    return Article(
        title=metadata["title"],
        lead=(
            None  # galleries don't have any
            if metadata["type"] == "gallery"
            else card.select_one("p[class*=__perex]").text.strip()
        ),
        image_url=parse_image_url(card),
        url=urljoin(URLS[0], card.select_one("h2 a")["href"]),
        # Tags are full of internal ones, e.g. 'obsah', and sections are too general
        tags=[],
        published_at=prague_midnight(date.fromisoformat(metadata["published"])),
    )


def parse_image_url(card: Tag) -> str:
    images = card.select(".e-ui-image__inner")
    largest = max(images, key=lambda image: int(image["data-width"]))
    # File names can contain spaces, so splitting by whitespace isn't enough
    _, retina_url = largest.img["srcset"].removesuffix(" 2x").split(" 1x, ")
    return retina_url
