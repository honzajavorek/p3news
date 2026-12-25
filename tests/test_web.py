import httpx2
import pytest

from p3news.models import EnclosedImage
from p3news.web import create_client, download, fetch_image_info


def test_download_retries_server_errors():
    statuses = iter([502, 200])
    transport = httpx2.MockTransport(lambda _: httpx2.Response(next(statuses)))

    assert download(create_client(transport), "https://example.com").status_code == 200


def test_download_gives_up_on_persistent_errors():
    transport = httpx2.MockTransport(lambda _: httpx2.Response(502))

    with pytest.raises(httpx2.HTTPStatusError):
        download(create_client(transport), "https://example.com")


def test_fetch_image_info_reads_only_headers():
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.method == "HEAD"
        return httpx2.Response(
            200, headers={"Content-Type": "image/webp", "Content-Length": "123"}
        )

    info = fetch_image_info(
        create_client(httpx2.MockTransport(handler)), "https://example.com/a.jpg"
    )

    assert (info.media_type, info.size) == ("image/webp", 123)


def test_fetch_image_info_measures_image_without_content_length():
    def respond(request: httpx2.Request) -> httpx2.Response:
        # Streamed content has no Content-Length
        content = iter([b"123", b"45"] if request.method == "GET" else [])
        return httpx2.Response(
            200, headers={"Content-Type": "image/webp"}, content=content
        )

    client = create_client(httpx2.MockTransport(respond))

    assert fetch_image_info(client, "https://example.com/a.webp") == EnclosedImage(
        media_type="image/webp", size=5
    )
