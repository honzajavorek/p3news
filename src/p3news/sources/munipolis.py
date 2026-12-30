import re
from datetime import datetime, timedelta

import httpx2
from bs4 import BeautifulSoup

from p3news.content import Content, clean, get_plain_text
from p3news.dates import PRAGUE
from p3news.models import Article


NAME = "Praha 3 na Munipolisu"
MAX_AGE = timedelta(days=30)
BOARD = "https://praha3.munipolis.cz"
ACCOUNT = 2484
GREETING = re.compile(r"^(?:(?:Vážení|Milí) sousedé|Dear neighbours),\s*")


def fetch(client: httpx2.Client) -> list[Article]:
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
    return parse(response.raise_for_status().json()["data"])


def parse(posts: list[dict]) -> list[Article]:
    articles = []
    for post in posts:
        if post["type"] != "news" or post["account"]["data"]["id"] != ACCOUNT:
            continue
        url = post["shareUrl"]
        if url != f"{BOARD}/timeline/{post['id']}":
            continue
        image = (post.get("image") or {}).get("data") or {}
        articles.append(
            Article(
                title=post["title"].strip(),
                url=url,
                published_at=datetime.strptime(
                    post["publishAt"], "%Y-%m-%d %H:%M:%S"
                ).replace(tzinfo=PRAGUE),
                image_url=image.get("path"),
                tags=[],
                html=post.get("descriptionHtml"),
            )
        )
    return articles


def extract(article: Article) -> Content:
    soup = BeautifulSoup(article.html or "", "html.parser")
    text = clean(soup.find_all(recursive=False))
    paragraph = text.find("p")
    if paragraph and GREETING.fullmatch(get_plain_text(paragraph)):
        paragraph.decompose()
        paragraph = text.find("p")
    if not paragraph:
        raise ValueError("No lead in Munipolis news")

    lead = GREETING.sub("", get_plain_text(paragraph))
    lead_html = None
    if paragraph.a:
        # Keep links in the page lead and plain text in Atom and the queue.
        if greeting := paragraph.find(string=GREETING):
            greeting.replace_with(GREETING.sub("", greeting))
        lead_html = paragraph.decode_contents().lstrip()
        lead_html = re.sub(r"^(?:<br/>\s*)+", "", lead_html)
    paragraph.decompose()
    return Content(lead, text.decode().strip(), lead_html)
