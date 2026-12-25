from bs4 import BeautifulSoup, Tag


def select_items(content: bytes, selector: str) -> list[Tag]:
    items = BeautifulSoup(content, "html.parser").select(selector)
    if not items:
        raise ValueError("No articles on the page")
    return items
