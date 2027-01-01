"""Temporary: which clients does Munipolis accept from GitHub's runners? Never prints tokens"""

import json
import re
import subprocess
import sys
import time

import httpx2
from bs4 import BeautifulSoup
from curl_cffi import requests as cffi


HOME = "https://praha3.munipolis.cz/"
URL = HOME + "mr-api-token"
P3NEWS = "P3news (+https://github.com/honzajavorek/p3news/)"
CHROME = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
)
AJAX = {
    "Accept": "application/json",
    "Accept-Language": "cs,en;q=0.8",
    "Referer": HOME,
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}


def show(name, status, headers, body):
    ok = status == 200 and "token" in body
    line = f"{name:28} {status} {'OK' if ok else 'REFUSED'}"
    if not ok:
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))[:160]
        kept = {k: v for k, v in headers.items() if k.lower() in KEPT}
        line += f" {json.dumps(kept)} {text}"
    print(line, flush=True)


KEPT = {"server", "via", "cf-ray", "cf-mitigated", "x-cache", "x-sucuri-id", "retry-after"}


def httpx_get(headers, first=None, http2=False):
    def run(name):
        with httpx2.Client(headers=headers, timeout=15, http2=http2) as client:
            if first:
                client.get(first)
            r = client.get(URL)
            show(name, r.status_code, r.headers, r.text)

    return run


def curl(*args):
    def run(name):
        out = subprocess.run(
            ["curl", "-s", "-w", "\n%{http_code}", *args, URL],
            capture_output=True, text=True, timeout=30,
        ).stdout
        body, status = out.rsplit("\n", 1)
        show(name, int(status), {}, body)

    return run


def impersonate(browser, first=None):
    def run(name):
        session = cffi.Session(impersonate=browser, timeout=15)
        if first:
            r = session.get(first)
            print(f"  homepage for {name}: {r.status_code}")
        r = session.get(URL, headers=AJAX)
        show(name, r.status_code, r.headers, r.text)

    return run


def chrome(name):
    dom = subprocess.run(
        ["google-chrome", "--headless=new", "--no-sandbox", "--dump-dom", URL],
        capture_output=True, text=True, timeout=60,
    ).stdout
    show(name, 200 if '"token"' in dom else 0, {}, dom)


VARIANTS = {
    "httpx as p3news": httpx_get({"User-Agent": P3NEWS, "Accept": "application/json"}),
    "httpx default": httpx_get({}),
    "httpx chrome UA": httpx_get({"User-Agent": CHROME, **AJAX}),
    "httpx chrome UA + homepage": httpx_get({"User-Agent": CHROME, **AJAX}, HOME),
    "curl default": curl(),
    "curl as p3news": curl("-A", P3NEWS),
    "curl chrome UA": curl("-A", CHROME),
    "cffi chrome": impersonate("chrome"),
    "cffi chrome + homepage": impersonate("chrome", HOME),
    "cffi firefox": impersonate("firefox"),
    "cffi safari": impersonate("safari"),
    "real chrome": chrome,
}

# Each runner starts elsewhere, so that a block caused by earlier requests shows
offset = int(sys.argv[1]) * 3
names = list(VARIANTS)
for name in names[offset:] + names[:offset]:
    try:
        VARIANTS[name](name)
    except Exception as e:
        print(f"{name:28} ERROR {e!r}", flush=True)
    time.sleep(3)

if offset == 0:
    from p3news.calendars import atrium, kultura3, vozovna
    from p3news.dates import PRAGUE
    from p3news.web import create_client, download
    from datetime import datetime, timedelta

    today = datetime.now(PRAGUE).date()
    with create_client() as client:
        for calendar in (atrium, vozovna):
            for url in calendar.get_urls(today, today + timedelta(days=30)):
                for item in kultura3.select(download(client, url).content):
                    texts = [n.get_text(" ", strip=True) for n in item.select(".date")]
                    print(calendar.NAME, repr(texts), item.select_one("a.card-btn")["href"])
