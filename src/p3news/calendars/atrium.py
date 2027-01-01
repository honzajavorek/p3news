from datetime import date

from bs4 import Tag

from p3news.calendars.kultura3 import parse_event, select
from p3news.events import Event


__all__ = ["NAME", "VENUES", "get_urls", "parse", "parse_page", "select"]

NAME = "Atrium Žižkov"

VENUES = ["Atrium Žižkov"]

parse_page = None


def get_urls(first_day: date, last_day: date) -> list[str]:
    return ["https://atriumzizkov.cz/program/"]


def parse(item: Tag, today: date) -> Event:
    return parse_event(item, NAME, today)
