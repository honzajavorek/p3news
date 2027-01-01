import logging
from operator import attrgetter
from uuid import NAMESPACE_URL, uuid5

import httpx2
import stamina
from bs4 import BeautifulSoup
from mastodon import Mastodon
from mastodon.errors import (
    MastodonNetworkError,
    MastodonServerError,
    MastodonVersionError,
)
from slugify import slugify

from p3news.models import Article
from p3news.portraits import MEDIA_TYPE
from p3news.web import RETRIES, download


logger = logging.getLogger(__name__)

HASHTAGS = ["praha3", "zizkov", "zpravy"]

# Mastodon.py itself waits when it hits the rate limit
with_retries = stamina.RetryingCaller(**RETRIES).on(
    (MastodonNetworkError, MastodonServerError, MastodonVersionError)
)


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
    account = with_retries(mastodon.me)
    # Mastodon returns at most 40 statuses per page, no matter the limit
    first_page = with_retries(mastodon.account_statuses, account["id"], limit=40)
    statuses = with_retries(mastodon.fetch_remaining, first_page)
    logger.info(f"Bot has {len(statuses)} statuses")
    return set().union(*(extract_links(status["content"]) for status in statuses))


def post_articles(
    mastodon: Mastodon, web: httpx2.Client, articles: list[Article], limit: int
) -> None:
    # Otherwise the first upload does this, and on failure assumes version 1.0.0
    with_retries(mastodon.retrieve_mastodon_version, fail_hard=True)
    for article in choose_articles(articles, fetch_posted_urls(mastodon), limit):
        logger.info(f"Posting {article.url}")
        media_ids = []
        if article.image_path:
            media = with_retries(
                mastodon.media_post, article.image_path.read_bytes(), MEDIA_TYPE
            )
            media_ids.append(media["id"])
        elif article.image_url:
            image = download(web, article.image_url)
            content_type = image.headers["Content-Type"]
            if is_attachable(content_type):
                media = with_retries(mastodon.media_post, image.content, content_type)
                media_ids.append(media["id"])
        with_retries(
            mastodon.status_post,
            format_status(article),
            language="cs",
            visibility="public",
            media_ids=media_ids,
            # A retry after a lost response mustn't post the article twice
            idempotency_key=str(uuid5(NAMESPACE_URL, article.url)),
        )
