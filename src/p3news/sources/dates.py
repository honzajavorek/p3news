from datetime import date, datetime, time

from p3news.dates import PRAGUE


def prague_midnight(day: date) -> datetime:
    return datetime.combine(day, time(), tzinfo=PRAGUE)
