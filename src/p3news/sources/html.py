from bs4 import BeautifulSoup, Tag

from p3news.content import get_text


__all__ = ["get_text", "select_items"]


def select_items(content: bytes, selector: str, noun: str = "articles") -> list[Tag]:
    items = BeautifulSoup(content, "html.parser").select(selector)
    if not items:
        raise ValueError(f"No {noun} on the page")
    return items
