from datetime import date, datetime, time
from zoneinfo import ZoneInfo


def prague_midnight(day: date) -> datetime:
    return datetime.combine(day, time(), tzinfo=ZoneInfo("Europe/Prague"))
