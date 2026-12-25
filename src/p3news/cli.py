import logging
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import click
import httpx2
from mastodon import Mastodon
from pydantic import TypeAdapter

from p3news.bot import post_articles
from p3news.feed import FEED_URL, build_feed, parse_published_dates
from p3news.models import Article, EnclosedImage
from p3news.sources import SOURCES, Source
from p3news.web import HEADERS, create_client, download, fetch_image_info


logger = logging.getLogger(__name__)

ARTICLES = TypeAdapter(list[Article])

articles_option = click.option(
    "-a",
    "--articles",
    "articles_path",
    default="articles.json",
    type=click.Path(path_type=Path, dir_okay=False),
    help="JSON file with articles, passed from build to post",
)


@click.group()
def main():
    """Prague 3 news aggregator"""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx2").setLevel(logging.WARNING)


@main.command()
@click.option(
    "-o",
    "--output",
    "feed_path",
    default="site/p3news.xml",
    type=click.Path(path_type=Path, dir_okay=False),
    help="Output file path for the feed",
)
@articles_option
@click.option("-w", "--wait", default=1, type=float, help="Seconds between requests")
def build(feed_path: Path, articles_path: Path, wait: float):
    """Fetch articles and write the feed, without posting anything"""
    today = datetime.now(ZoneInfo("Europe/Prague")).date()
    articles: list[Article] = []
    images: dict[str, EnclosedImage] = {}
    failed = []
    with create_client() as client:
        for name, source in SOURCES.items():
            logger.info(f"Fetching {name}")
            try:
                source_articles = fetch_articles(client, source, today, wait)
                source_images = fetch_images(client, source_articles, wait)
            except Exception:  # one broken source mustn't stop the others
                logger.exception(f"Source {name} failed")
                failed.append(name)
            else:
                logger.info(f"Found {len(source_articles)} articles")
                articles.extend(source_articles)
                images.update(source_images)

    if articles:
        feed_path.parent.mkdir(parents=True, exist_ok=True)
        feed_path.write_bytes(build_feed(articles, images))
        articles_path.write_bytes(ARTICLES.dump_json(articles, indent=2))
        logger.info(f"Wrote {len(articles)} articles to {feed_path}")
    if failed:
        raise click.ClickException(f"Failed sources: {', '.join(failed)}")
    if not articles:
        raise click.ClickException("No articles found")


def fetch_articles(
    client: httpx2.Client, source: Source, today: date, wait: float
) -> list[Article]:
    articles = []
    for url in source.URLS:
        articles.extend(source.parse(download(client, url).content, today))
        time.sleep(wait)
    if not source.HAS_DATES:
        first_seen = parse_published_dates(download(client, FEED_URL).content)
        articles = keep_first_seen(articles, first_seen)
    if source.MAX_AGE is not None:
        articles = keep_recent(articles, today, source.MAX_AGE)
    return articles


def keep_first_seen(
    articles: list[Article], first_seen: dict[str, datetime]
) -> list[Article]:
    return [
        article.model_copy(
            update={"published_at": first_seen.get(article.url, article.published_at)}
        )
        for article in articles
    ]


def keep_recent(
    articles: list[Article], today: date, max_age: timedelta
) -> list[Article]:
    return [
        article
        for article in articles
        if today - article.published_at.date() <= max_age
    ]


def fetch_images(
    client: httpx2.Client, articles: list[Article], wait: float
) -> dict[str, EnclosedImage]:
    images = {}
    for article in articles:
        if article.image_url:
            images[article.image_url] = fetch_image_info(client, article.image_url)
            time.sleep(wait)
    return images


@main.command()
@articles_option
@click.option(
    "-l",
    "--limit",
    default=1,
    type=click.IntRange(min=0),
    help="How many articles to post",
)
@click.option(
    "--server-url", default="https://mastodonczech.cz/", help="Mastodon server URL"
)
@click.option(
    "--access-token",
    envvar="MASTODON_ACCESS_TOKEN",
    required=True,
    help="Mastodon access token",
)
def post(articles_path: Path, limit: int, server_url: str, access_token: str):
    """Publicly post articles which aren't on Mastodon yet"""
    articles = ARTICLES.validate_json(articles_path.read_bytes())
    mastodon = Mastodon(
        api_base_url=server_url,
        user_agent=HEADERS["User-Agent"],
        access_token=access_token,
    )
    with create_client() as client:
        post_articles(mastodon, client, articles, limit)
