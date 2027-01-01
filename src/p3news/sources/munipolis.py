import re
from datetime import datetime, timedelta

import httpx2
from bs4 import BeautifulSoup, Tag

from p3news.content import Content, clean, get_plain_text
from p3news.dates import PRAGUE
from p3news.models import Article
from p3news.web import retry_web


NAME = "Praha 3 na Munipolisu"
MAX_AGE = timedelta(days=30)
BOARD = "https://praha3.munipolis.cz"
ACCOUNT = 2484
GREETING = re.compile(r"^(?:(?:Vážení|Milí) sousedé|Dear neighbours),\s*")
LETTER = re.compile(r"[^\W\d_]")


def fetch(client: httpx2.Client) -> list[Article]:
    return parse(download_posts(client))


@retry_web
def download_posts(client: httpx2.Client) -> list[dict]:
    """Download the latest posts, each attempt with a fresh guest token"""
    headers = {"Accept": "application/json"}
    guest = client.get(f"{BOARD}/mr-api-token", headers=headers)
    token = guest.raise_for_status().json()["token"]
    response = client.post(
        "https://api.munipolis.com/api/timeline",
        headers={
            **headers,
            "Authorization": f"Bearer {token}",
            "X-HTTP-METHOD-OVERRIDE": "GET",
            "pagination": "cursor",
        },
        json={
            "filter": {"types": ["news"], "accountIds": [ACCOUNT]},
            "include": ["account", "files", "images"],
            "order": ["-publishAt"],
            "cursor": None,
            "perPage": 50,
            "includeExpiredPosts": False,
        },
        follow_redirects=False,
    )
    return response.raise_for_status().json()["data"]


def parse(posts: list[dict]) -> list[Article]:
    articles = []
    for post in posts:
        if post["type"] != "news" or post["account"]["data"]["id"] != ACCOUNT:
            raise ValueError("Unexpected post in the Praha 3 news timeline")
        url = post["shareUrl"]
        number = post["id"]
        if type(number) is not int or number < 1 or url != f"{BOARD}/timeline/{number}":
            raise ValueError("Unexpected Munipolis news URL")
        articles.append(
            Article(
                title=post["title"].strip(),
                url=url,
                published_at=datetime.strptime(
                    post["publishAt"], "%Y-%m-%d %H:%M:%S"
                ).replace(tzinfo=PRAGUE),
                image_url=image_url(post["image"]),
                tags=[],
                html=post.get("descriptionHtml"),
            )
        )
    return articles


def image_url(image: dict) -> str | None:
    if image == {}:
        return None
    data = image.get("data") if isinstance(image, dict) else None
    path = data.get("path") if isinstance(data, dict) else None
    if not isinstance(path, str) or not path.startswith(
        "https://timeline-storage.munipolis.com/"
    ):
        raise ValueError("Unexpected Munipolis image")
    return path


def extract(article: Article) -> Content:
    soup = BeautifulSoup(article.html or "", "html.parser")
    text = clean(soup.find_all(recursive=False))
    paragraph = text.find("p")
    opening = get_plain_text(paragraph) if paragraph else ""
    if GREETING.match(opening):
        if GREETING.fullmatch(opening):
            paragraph.decompose()
            paragraph = text.find("p")
        else:
            remove_greeting(paragraph)
        if paragraph and (first := paragraph.find(string=LETTER)):
            first.replace_with(LETTER.sub(lambda m: m[0].upper(), first, count=1))
    if not paragraph:
        raise ValueError("No lead in Munipolis news")

    lead = get_plain_text(paragraph)
    lead_html = None
    if paragraph.a:
        # Keep links in the page lead and plain text in Atom and the queue.
        lead_html = paragraph.decode_contents().lstrip()
        lead_html = re.sub(r"^(?:<br/>\s*)+", "", lead_html)
    paragraph.decompose()
    return Content(lead, text.decode().strip(), lead_html)


def remove_greeting(paragraph: Tag) -> None:
    # The greeting may span several text nodes inside formatting tags.
    for node in list(paragraph.strings):
        if "," in node:
            node.replace_with(node.partition(",")[2].lstrip())
            break
        node.extract()
