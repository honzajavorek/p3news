import httpx2
import stamina

from p3news.models import EnclosedImage


HEADERS = {
    "User-Agent": "P3news (+https://github.com/honzajavorek/p3news/)",
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,image/png,image/svg+xml,*/*;q=0.8"
    ),
}


def create_client(transport: httpx2.BaseTransport | None = None) -> httpx2.Client:
    return httpx2.Client(
        headers=HEADERS, follow_redirects=True, timeout=15, transport=transport
    )


@stamina.retry(on=httpx2.HTTPError, attempts=3)
def download(client: httpx2.Client, url: str) -> httpx2.Response:
    return client.get(url).raise_for_status()


@stamina.retry(on=httpx2.HTTPError, attempts=3)
def fetch_image_info(client: httpx2.Client, url: str) -> EnclosedImage:
    # Compressed responses don't have to come with Content-Length
    response = client.head(url, headers={"Accept-Encoding": "identity"})
    response.raise_for_status()
    size = response.headers.get("Content-Length")
    if size is None:
        size = len(download(client, url).content)
    return EnclosedImage(media_type=response.headers["Content-Type"], size=int(size))
