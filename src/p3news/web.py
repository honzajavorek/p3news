import logging

import httpx2
import stamina
from stamina.instrumentation import RetryDetails


logger = logging.getLogger(__name__)


HEADERS = {
    "User-Agent": "P3news (+https://github.com/honzajavorek/p3news/)",
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,image/png,image/svg+xml,*/*;q=0.8"
    ),
}

# Shared by everything that talks to the network, waits roughly 1, 2 and 4 seconds.
# Without a total timeout, as that would prevent retries of slow requests
RETRIES = {"attempts": 4, "wait_initial": 1, "timeout": None}

retry_web = stamina.retry(on=httpx2.HTTPError, **RETRIES)


def log_retry(details: RetryDetails) -> None:
    cause = details.caused_by.__cause__ or details.caused_by
    logger.warning(f"Retrying in {details.wait_for:.1f} s: {cause!r}")


def create_client(transport: httpx2.BaseTransport | None = None) -> httpx2.Client:
    return httpx2.Client(
        headers=HEADERS, follow_redirects=True, timeout=15, transport=transport
    )


@retry_web
def download(client: httpx2.Client, url: str) -> httpx2.Response:
    return client.get(url).raise_for_status()
