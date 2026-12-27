import logging
from io import BytesIO
from operator import attrgetter

import httpx2
from bs4 import BeautifulSoup
from mastodon import Mastodon
from slugify import slugify

from p3news.models import Article
from p3news.portraits import MEDIA_TYPE
from p3news.web import download


logger = logging.getLogger(__name__)

HASHTAGS = ["praha3", "zizkov", "zpravy"]


def extract_links(html: str) -> set[str]:
    return {a["href"] for a in BeautifulSoup(html, "html.parser").select("a[href]")}


def choose_articles(
    articles: list[Article], posted_urls: set[str], limit: int
) -> list[Article]:
    unposted = [article for article in articles if article.url not in posted_urls]
    return sorted(unposted, key=attrgetter("published_at"))[:limit]


def format_status(article: Article) -> str:
    hashtags = [slugify(tag, separator="") for tag in article.tags] + HASHTAGS
    text = " ".join(f"#{hashtag}" for hashtag in dict.fromkeys(hashtags))
    return f"{article.title} — {article.url}\n\n{text}"


def is_attachable(content_type: str) -> bool:
    if not content_type.startswith("image/"):
        raise ValueError(f"Expected an image, got {content_type}")
    return content_type != "image/svg+xml"  # Mastodon doesn't accept SVG


def fetch_posted_urls(mastodon: Mastodon) -> set[str]:
    # Mastodon returns at most 40 statuses per page, no matter the limit
    first_page = mastodon.account_statuses(mastodon.me()["id"], limit=40)
    statuses = mastodon.fetch_remaining(first_page)
    logger.info(f"Bot has {len(statuses)} statuses")
    return set().union(*(extract_links(status["content"]) for status in statuses))


def post_articles(
    mastodon: Mastodon, web: httpx2.Client, articles: list[Article], limit: int
) -> None:
    for article in choose_articles(articles, fetch_posted_urls(mastodon), limit):
        logger.info(f"Posting {article.url}")
        media_ids = []
        if article.image_path:
            media = mastodon.media_post(
                BytesIO(article.image_path.read_bytes()), MEDIA_TYPE
            )
            media_ids.append(media["id"])
        elif article.image_url:
            image = download(web, article.image_url)
            content_type = image.headers["Content-Type"]
            if is_attachable(content_type):
                media = mastodon.media_post(BytesIO(image.content), content_type)
                media_ids.append(media["id"])
        mastodon.status_post(
            format_status(article),
            language="cs",
            visibility="public",
            media_ids=media_ids,
        )
