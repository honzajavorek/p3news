from datetime import datetime
from operator import attrgetter
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

from slugify import slugify

from p3news.models import Article, EnclosedImage
from p3news.sources.rss import parse_entries, parse_published_at


FEED_URL = "https://honzajavorek.github.io/p3news/p3news.xml"

NAMESPACE = "http://www.w3.org/2005/Atom"

FEED_ID = "bvRcCoa!d_UeE4WBeZLcG6qnB*!9xP"


def parse_published_dates(content: bytes) -> dict[str, datetime]:
    return {
        entry.link: parse_published_at(entry).astimezone(ZoneInfo("Europe/Prague"))
        for entry in parse_entries(content)
    }


def build_feed(articles: list[Article], images: dict[str, EnclosedImage]) -> bytes:
    articles = sorted(articles, key=attrgetter("published_at"), reverse=True)

    feed = ET.Element("feed", {"xmlns": NAMESPACE, "xml:lang": "cs"})
    add_text(feed, "id", FEED_ID)
    add_text(feed, "title", "P3news")
    add_text(feed, "updated", articles[0].published_at.isoformat())
    author = ET.SubElement(feed, "author")
    add_text(author, "name", "Honza Javorek")
    add_text(author, "email", "mail@honzajavorek.cz")
    add_link(feed, "alternate", "https://github.com/honzajavorek/p3news")
    for article in articles:
        add_entry(feed, article, images)
    return ET.tostring(feed, encoding="utf-8", xml_declaration=True)


def add_entry(
    feed: ET.Element, article: Article, images: dict[str, EnclosedImage]
) -> None:
    entry = ET.SubElement(feed, "entry")
    add_text(entry, "id", article.url)
    add_text(entry, "title", article.title)
    add_text(entry, "updated", article.published_at.isoformat())
    add_text(entry, "published", article.published_at.isoformat())
    add_text(entry, "summary", article.lead)
    add_link(entry, "alternate", article.url)
    if article.image_url:
        image = images[article.image_url]
        add_link(
            entry,
            "enclosure",
            article.image_url,
            type=image.media_type,
            length=str(image.size),
        )
    for tag in article.tags:
        ET.SubElement(entry, "category", {"term": slugify(tag), "label": tag})


def add_text(parent: ET.Element, name: str, text: str) -> None:
    ET.SubElement(parent, name).text = text


def add_link(parent: ET.Element, rel: str, href: str, **attributes: str) -> None:
    ET.SubElement(parent, "link", {"rel": rel, "href": href, **attributes})
