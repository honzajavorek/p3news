from xml.etree import ElementTree as ET

from slugify import slugify

from p3news.models import EnclosedImage, Story, newest_first
from p3news.pages import SITE_URL


NAMESPACE = "http://www.w3.org/2005/Atom"

FEED_ID = "bvRcCoa!d_UeE4WBeZLcG6qnB*!9xP"


def build_feed(stories: list[Story], images: dict[str, EnclosedImage]) -> bytes:
    stories = newest_first(stories)

    feed = ET.Element("feed", {"xmlns": NAMESPACE, "xml:lang": "cs"})
    add_text(feed, "id", FEED_ID)
    add_text(feed, "title", "P3news")
    add_text(feed, "updated", stories[0].published_at.isoformat())
    author = ET.SubElement(feed, "author")
    add_text(author, "name", "Honza Javorek")
    add_text(author, "email", "mail@honzajavorek.cz")
    add_link(feed, "alternate", SITE_URL)
    for story in stories:
        add_entry(feed, story, images)
    return ET.tostring(feed, encoding="utf-8", xml_declaration=True)


def add_entry(feed: ET.Element, story: Story, images: dict[str, EnclosedImage]) -> None:
    entry = ET.SubElement(feed, "entry")
    add_text(entry, "id", story.url)
    add_text(entry, "title", story.title)
    add_text(entry, "updated", story.published_at.isoformat())
    add_text(entry, "published", story.published_at.isoformat())
    add_text(entry, "summary", story.lead)
    add_link(entry, "alternate", story.url)
    if story.image_url:
        image = images[story.image_url]
        add_link(
            entry,
            "enclosure",
            story.image_url,
            type=image.media_type,
            length=str(image.size),
        )
    for tag in story.tags:
        ET.SubElement(entry, "category", {"term": slugify(tag), "label": tag})


def add_text(parent: ET.Element, name: str, text: str) -> None:
    ET.SubElement(parent, name).text = text


def add_link(parent: ET.Element, rel: str, href: str, **attributes: str) -> None:
    ET.SubElement(parent, "link", {"rel": rel, "href": href, **attributes})
