from bs4 import BeautifulSoup, Tag


def select_items(content: bytes, selector: str, noun: str = "articles") -> list[Tag]:
    items = BeautifulSoup(content, "html.parser").select(selector)
    if not items:
        raise ValueError(f"No {noun} on the page")
    return items


def get_text(element: Tag) -> str:
    return " ".join(element.get_text().split())
