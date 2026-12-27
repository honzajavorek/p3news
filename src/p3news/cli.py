import logging
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import click
import httpx2
from mastodon import Mastodon
from pydantic import TypeAdapter

from p3news.bot import post_articles
from p3news.calendars import CALENDARS, Calendar
from p3news.content import Content, extract_content, parse_author
from p3news.dates import PRAGUE
from p3news.events import Event, keep_unfinished, keep_upcoming, merge_calendars
from p3news.feed import build_feed
from p3news.models import Article, EnclosedImage, Story
from p3news.pages import (
    SITE_URL,
    STYLESHEET,
    article_path,
    page_picture_path,
    picture_path,
    render_article,
    render_index,
)
from p3news.pictures import optimize_picture
from p3news.portraits import MEDIA_TYPE, add_portrait, read_photo
from p3news.sources import SOURCES, Source
from p3news.web import HEADERS, create_client, download, fetch_image_info


logger = logging.getLogger(__name__)

ARTICLES = TypeAdapter(list[Article])
STORIES = TypeAdapter(list[Story])

CALENDAR_PERIOD = timedelta(days=30)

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
    """Fetch articles and write the feed and the website, without posting anything"""
    today = datetime.now(PRAGUE).date()
    stories: list[Story] = []
    images: dict[str, EnclosedImage] = {}
    failed_sources = []
    failed_articles = []
    with create_client() as client:
        for slug, source in SOURCES.items():
            logger.info(f"Fetching {slug}")
            try:
                articles = fetch_articles(client, source, today, wait)
                source_stories, broken = fetch_stories(
                    client, slug, source, articles, feed_path.parent, wait
                )
                source_images = fetch_images(client, source_stories, wait)
            except Exception:  # one broken source mustn't stop the others
                logger.exception(f"Source {slug} failed")
                failed_sources.append(slug)
            else:
                logger.info(f"Found {len(source_stories)} articles")
                stories.extend(source_stories)
                images.update(source_images)
                failed_articles.extend(broken)
        events, failed_calendars = fetch_calendars(client, today, wait)

    if stories:
        feed_path.parent.mkdir(parents=True, exist_ok=True)
        feed_path.write_bytes(build_feed(stories, images))
        write_pages(feed_path.parent, stories, events)
        articles_path.write_bytes(STORIES.dump_json(stories, indent=2))
        logger.info(f"Wrote {len(stories)} articles to {feed_path}")
    errors = []
    if failed_sources:
        errors.append(f"Failed sources: {', '.join(failed_sources)}")
    if failed_articles:
        errors.append(f"Failed articles: {', '.join(failed_articles)}")
    if failed_calendars:
        errors.append(f"Failed calendars: {', '.join(failed_calendars)}")
    if errors:
        raise click.ClickException("; ".join(errors))
    if not stories:
        raise click.ClickException("No articles found")


def fetch_articles(
    client: httpx2.Client, source: Source, today: date, wait: float
) -> list[Article]:
    articles = []
    for url in source.URLS:
        articles.extend(source.parse(download(client, url).content, today))
        time.sleep(wait)
    if source.MAX_AGE is not None:
        articles = keep_recent(articles, today, source.MAX_AGE)
    return articles


def keep_recent(
    articles: list[Article], today: date, max_age: timedelta
) -> list[Article]:
    return [
        article
        for article in articles
        if today - article.published_at.date() <= max_age
    ]


def fetch_stories(
    client: httpx2.Client,
    source_slug: str,
    source: Source,
    articles: list[Article],
    site_path: Path,
    wait: float,
) -> tuple[list[Story], list[str]]:
    """Fetch texts of articles, returning also URLs of those which failed"""
    stories = []
    failed = []
    for article in articles:
        try:
            page = download(client, article.url).content
            content = extract_content(page, source.DROP, article.lead)
            story = create_story(article, content, source.NAME, source_slug)
            story = edit_picture(client, story, site_path, wait)
            story = save_page_picture(client, story, site_path, wait)
        except Exception:  # one broken article mustn't stop the others
            logger.exception(f"Article {article.url} failed")
            failed.append(article.url)
        else:
            stories.append(story)
        time.sleep(wait)
    return stories, failed


def create_story(
    article: Article, content: Content, source_name: str, source_slug: str
) -> Story:
    title = article.title
    author = None
    if article.author_in_lead:
        author = parse_author(content.lead)
        title = f"{author}: {title}"
    return Story(
        **article.model_dump(exclude={"title", "lead"}),
        title=title,
        lead=content.lead,
        text=content.text,
        source_name=source_name,
        source_slug=source_slug,
        author=author,
    )


def edit_picture(
    client: httpx2.Client, story: Story, site_path: Path, wait: float
) -> Story:
    """Put a photo of the author into the picture of a story, if there is one"""
    if story.author is None or story.image_url is None:
        return story
    photo = read_photo(story.author)
    if photo is None:
        logger.warning(f"No photo of {story.author}")
        return story
    original = download(client, story.image_url).content
    time.sleep(wait)
    picture = add_portrait(original, photo)
    relative_path = picture_path(story)
    path = site_path / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(picture)
    return story.model_copy(
        update={"image_url": SITE_URL + relative_path, "image_path": path}
    )


def save_page_picture(
    client: httpx2.Client, story: Story, site_path: Path, wait: float
) -> Story:
    """Save a small version of the picture for the article page, if there is any"""
    if story.image_url is None:
        return story
    if story.image_path:
        original = story.image_path.read_bytes()
    else:
        original = download(client, story.image_url).content
        time.sleep(wait)
    picture, size = optimize_picture(original)
    path = site_path / page_picture_path(story)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(picture)
    return story.model_copy(update={"picture_size": size})


def fetch_calendars(
    client: httpx2.Client, today: date, wait: float
) -> tuple[list[Event], list[str]]:
    """Fetch and merge calendars, returning also slugs of those with failures"""
    events: dict[str, list[Event]] = {}
    failed = []
    for slug, calendar in CALENDARS.items():
        logger.info(f"Fetching calendar {slug}")
        try:
            events[slug], is_complete = fetch_events(client, calendar, today, wait)
        except Exception:  # one broken calendar mustn't stop the others
            logger.exception(f"Calendar {slug} failed")
            failed.append(slug)
        else:
            logger.info(f"Found {len(events[slug])} events")
            if not is_complete:
                failed.append(slug)
    own_venues = {venue for calendar in CALENDARS.values() for venue in calendar.VENUES}
    return merge_calendars(events, own_venues), failed


def fetch_events(
    client: httpx2.Client, calendar: Calendar, today: date, wait: float
) -> tuple[list[Event], bool]:
    """Fetch upcoming events, returning also whether all of them could be parsed"""
    last_day = today + CALENDAR_PERIOD
    events = []
    is_complete = True
    for url in calendar.get_urls(today, last_day):
        for item in calendar.select(download(client, url).content):
            try:
                event = calendar.parse(item, today)
            except Exception:  # one broken event mustn't stop the others
                logger.exception(f"Event of {calendar.NAME} failed")
                is_complete = False
            else:
                if event:
                    events.append(event)
        time.sleep(wait)
    if calendar.parse_page:
        # An event which has started can still have upcoming sessions on its page
        events = keep_unfinished(events, today, last_day)
        events, are_pages_complete = fetch_event_pages(client, calendar, events, wait)
        is_complete = is_complete and are_pages_complete
    return keep_upcoming(events, today, last_day), is_complete


def fetch_event_pages(
    client: httpx2.Client, calendar: Calendar, events: list[Event], wait: float
) -> tuple[list[Event], bool]:
    """Add details from pages of events, returning also whether all of them worked"""
    detailed_events = []
    is_complete = True
    for event in events:
        try:
            page = download(client, event.url).content
            detailed_events.extend(calendar.parse_page(event, page))
        except Exception:  # one broken page mustn't stop the others
            logger.exception(f"Event {event.url} failed")
            is_complete = False
        time.sleep(wait)
    return detailed_events, is_complete


def write_pages(site_path: Path, stories: list[Story], events: list[Event]) -> None:
    (site_path / STYLESHEET.name).write_bytes(STYLESHEET.read_bytes())
    index_path = site_path / "index.html"
    index_path.write_text(render_index(stories, events), encoding="utf-8")
    for story in stories:
        path = site_path / article_path(story)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_article(story), encoding="utf-8")


def fetch_images(
    client: httpx2.Client, articles: list[Article], wait: float
) -> dict[str, EnclosedImage]:
    images = {}
    for article in articles:
        if article.image_path:
            images[article.image_url] = EnclosedImage(
                media_type=MEDIA_TYPE, size=article.image_path.stat().st_size
            )
        elif article.image_url:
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
