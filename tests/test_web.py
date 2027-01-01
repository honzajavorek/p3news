import time

import httpx2
import pytest
import stamina

from p3news.web import create_client, download


def test_download_retries_server_errors():
    statuses = iter([502, 200])
    transport = httpx2.MockTransport(lambda _: httpx2.Response(next(statuses)))

    assert download(create_client(transport), "https://example.com").status_code == 200


def test_download_gives_up_on_persistent_errors():
    transport = httpx2.MockTransport(lambda _: httpx2.Response(502))

    with pytest.raises(httpx2.HTTPStatusError):
        download(create_client(transport), "https://example.com")


def test_slow_requests_are_retried(monkeypatch):
    now = 0
    requests = []

    def pass_time(seconds):
        nonlocal now
        now += seconds

    def time_out(request):
        requests.append(request)
        pass_time(60)
        raise httpx2.ReadTimeout("Too slow", request=request)

    monkeypatch.setattr(time, "monotonic", lambda: now)
    monkeypatch.setattr(time, "sleep", pass_time)
    stamina.set_testing(False)  # testing mode ignores the real policy

    with pytest.raises(httpx2.ReadTimeout):
        download(create_client(httpx2.MockTransport(time_out)), "https://example.com")

    assert len(requests) == 4
    assert now > 4 * 60
