from datetime import date, datetime, timedelta
from urllib.parse import urljoin

from bs4 import Tag

from p3news.dates import PRAGUE
from p3news.models import Article
from p3news.sources.html import select_items


BASE_URL = "https://www.prahain.cz/"

NAME = "PrahaIN.cz"

URLS = [f"{BASE_URL}tagy/praha-3.htm"]

MAX_AGE = timedelta(days=30)

# There can be a non-breaking space at the end
READ_NEXT = 'p[normalize-space(translate(., "\xa0", " "))="Dále čtěte:"]'

DROP = [
    # Everything around the article
    (
        '//body//*[not(ancestor-or-self::*[@id="article"])'
        ' and not(descendant::*[@id="article"])]'
    ),
    '//div[contains(@class, "tools")]',
    '//div[@class="clk-image"]',
    '//div[@class="related-articles"]',
    '//div[@class="galerie-related"]',
    # Paragraphs which are just links to other articles, then their heading
    f"//p[preceding-sibling::{READ_NEXT}][normalize-space()=normalize-space(.//a)]",
    f"//{READ_NEXT}",
]


def parse(content: bytes, today: date) -> list[Article]:
    # The sidebar has articles too, but they aren't about Praha 3
    items = select_items(content, ".main-clk, .horizontal-clk .article")
    return [parse_article(item, today) for item in items]


def parse_article(item: Tag, today: date) -> Article:
    link = item.select_one("h2 a")
    return Article(
        title=link.text.strip(),
        # Only the first article comes with a large image
        image_url=urljoin(BASE_URL, item.img["src"].replace("/thumbs/t1-", "/")),
        url=link["href"],
        tags=[item.select_one(".sekce").text.strip()],
        published_at=parse_date(item.select_one(".tls-dtm").get_text(" "), today),
    )


def parse_date(text: str, today: date) -> datetime:
    text = text.replace("dnes", f"{today:%d. %m. %Y}")
    return datetime.strptime(text, "%d. %m. %Y %H:%M").replace(tzinfo=PRAGUE)
