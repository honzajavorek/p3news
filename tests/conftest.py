from datetime import UTC, datetime
from pathlib import Path

import pytest
import stamina

from p3news.models import Article, Story


@pytest.fixture(autouse=True)
def no_retry_delays():
    stamina.set_testing(True, attempts=3, cap=True)
    yield
    stamina.set_testing(False)


@pytest.fixture
def read_fixture():
    return lambda name: (Path(__file__).parent / "fixtures" / name).read_bytes()


@pytest.fixture
def create_article():
    def create(slug: str = "a", day: int = 1, **kwargs) -> Article:
        defaults = {
            "title": f"Title {slug}",
            "lead": f"Lead {slug}",
            "url": f"https://example.com/{slug}",
            "tags": ["Aktuality"],
            "published_at": datetime(2026, 12, day, tzinfo=UTC),
        }
        return Article(**(defaults | kwargs))

    return create


@pytest.fixture
def create_story(create_article):
    def create(slug: str = "a", day: int = 1, **kwargs) -> Story:
        defaults = {
            "text": f"<p>Text {slug}</p>",
            "source_name": "Praha 3",
            "source_slug": "praha3",
        }
        article = create_article(slug, day)
        return Story(**(article.model_dump() | defaults | kwargs))

    return create
