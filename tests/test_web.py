import httpx2
import pytest

from p3news.web import create_client, download


def test_download_retries_server_errors():
    statuses = iter([502, 200])
    transport = httpx2.MockTransport(lambda _: httpx2.Response(next(statuses)))

    assert download(create_client(transport), "https://example.com").status_code == 200


def test_download_gives_up_on_persistent_errors():
    transport = httpx2.MockTransport(lambda _: httpx2.Response(502))

    with pytest.raises(httpx2.HTTPStatusError):
        download(create_client(transport), "https://example.com")
