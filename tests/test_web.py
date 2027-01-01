import time

import httpx2
import pytest
import stamina
from stamina.instrumentation import RetryDetails

from p3news.web import create_client, download, log_retry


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


@pytest.mark.parametrize("is_wrapped", [True, False])
def test_log_retry_shows_original_cause(caplog, is_wrapped):
    error = OSError("Connection reset")
    if is_wrapped:
        error, error.__cause__ = RuntimeError("Wrapper"), error
    details = RetryDetails(
        name="download",
        args=(),
        kwargs={},
        retry_num=1,
        wait_for=1.25,
        waited_so_far=0,
        caused_by=error,
    )

    log_retry(details)

    assert caplog.messages == ["Retrying in 1.2 s: OSError('Connection reset')"]
