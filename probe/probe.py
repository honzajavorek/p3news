"""Temporary: does the current client pass from other kinds of runners? Never prints tokens"""

import httpx2

from p3news.sources.munipolis import ACCOUNT, BOARD
from p3news.web import create_client


BODY = {
    "filter": {"types": ["news"], "accountIds": [ACCOUNT]},
    "include": ["account"],
    "order": ["-publishAt"],
    "cursor": None,
    "perPage": 2,
    "includeExpiredPosts": False,
}


def timeline(client, token=None):
    headers = {"Accept": "application/json", "X-HTTP-METHOD-OVERRIDE": "GET", "pagination": "cursor"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = client.post("https://api.munipolis.com/api/timeline", headers=headers, json=BODY)
    print(f"RESULT timeline token={bool(token)} {r.status_code} {r.headers.get('server')} {len(r.content)} B")


with create_client() as client:
    try:
        timeline(client)
    except httpx2.HTTPError as e:
        print(f"RESULT timeline {e!r}")
    r = client.get(f"{BOARD}/mr-api-token", headers={"Accept": "application/json"})
    print(f"RESULT token {r.status_code} {r.headers.get('server')}")
    if r.status_code == 200:
        timeline(client, r.json()["token"])
