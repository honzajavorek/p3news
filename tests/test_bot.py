import json

import httpx2
import pytest
import requests
from mastodon import Mastodon
from mastodon.errors import MastodonAPIError, MastodonServerError, MastodonVersionError
from requests.adapters import BaseAdapter

from p3news.bot import choose_articles, extract_links, format_status, post_articles
from p3news.web import create_client


SERVER_URL = "https://mastodon.example"


class MastodonServer(BaseAdapter):
    """Just enough of the Mastodon API, including its limit of 40 statuses a page"""

    def __init__(self, posted_urls: list[str]):
        super().__init__()
        self.statuses = [
            {"id": str(1000 - i), "content": f'<p><a href="{url}">link</a></p>'}
            for i, url in enumerate(posted_urls)
        ]
        self.posted: list[str] = []
        self.posted_media_ids: list[list[str]] = []
        self.uploads = 0
        self.upload_bodies: list[bytes] = []
        self.failures: dict[tuple[str, str], list[int | None]] = {}
        self.idempotent: dict[str, dict] = {}

    def send(self, request, **kwargs):
        url = httpx2.URL(request.url)
        headers = {"Content-Type": "application/json"}
        # A failure is a status code, or None for a response lost on the way
        failures = self.failures.get((request.method, url.path), [])
        failure = failures.pop(0) if failures else 200
        if failure is not None and failure != 200:
            return self.respond(request, failure, {"error": "Failed"}, headers)
        match request.method, url.path:
            case "GET", "/api/v1/instance/":
                data = {"version": "4.5.0"}
            case "GET", "/api/v2/instance/":
                data = {"version": "4.5.0", "api_versions": {"mastodon": 7}}
            case "GET", "/api/v1/accounts/verify_credentials":
                data = {"id": "1"}
            case "GET", "/api/v1/accounts/1/statuses":
                limit = min(int(url.params.get("limit", 20)), 40)
                max_id = int(url.params.get("max_id", 10_000))
                older = [s for s in self.statuses if int(s["id"]) < max_id]
                data = older[:limit]
                if len(older) > limit:
                    next_url = url.copy_set_param("max_id", data[-1]["id"])
                    headers["Link"] = f'<{next_url}>; rel="next"'
            case "POST", "/api/v1/statuses":
                key = request.headers["Idempotency-Key"]
                if key not in self.idempotent:
                    params = httpx2.QueryParams(request.body)
                    self.posted.append(params["status"])
                    self.posted_media_ids.append(params.get_list("media_ids[]"))
                    self.idempotent[key] = {"id": "2000", "content": ""}
                data = self.idempotent[key]
            case "POST", "/api/v2/media":
                self.uploads += 1
                self.upload_bodies.append(request.body)
                data = {"id": "3000", "url": f"{SERVER_URL}/media"}
            case _:
                raise AssertionError(f"Unexpected request: {request.method} {url}")
        if failure is None:
            raise requests.ConnectionError("Response lost")
        return self.respond(request, 200, data, headers)

    def respond(self, request, status_code, data, headers):
        response = requests.Response()
        response.status_code = status_code
        response.request = request
        response.url = request.url
        response.headers.update(headers)
        response._content = json.dumps(data).encode()
        return response

    def close(self):
        pass


def connect(server: MastodonServer) -> Mastodon:
    session = requests.Session()
    session.mount(SERVER_URL, server)
    return Mastodon(api_base_url=SERVER_URL, access_token="token", session=session)


def failing_web():
    def handler(request):
        raise AssertionError(f"Unexpected download: {request.url}")

    return create_client(httpx2.MockTransport(handler))


def web(content_type: str = "image/webp"):
    return create_client(
        httpx2.MockTransport(
            lambda _: httpx2.Response(
                200, content=b"image", headers={"Content-Type": content_type}
            )
        )
    )


def test_article_posted_long_ago_is_not_reposted(create_article):
    article = create_article("old")
    server = MastodonServer(
        [f"https://example.com/{i}" for i in range(90)] + [article.url]
    )

    post_articles(connect(server), web(), [article], limit=1)

    assert server.posted == []


def test_new_article_is_posted(create_article):
    server = MastodonServer([])

    post_articles(connect(server), web(), [create_article("new")], limit=1)

    assert len(server.posted) == 1
    assert "https://example.com/new" in server.posted[0]
    assert server.uploads == 0


@pytest.mark.parametrize(
    ("content_type", "uploads"), [("image/webp", 1), ("image/svg+xml", 0)]
)
def test_image_is_attached_unless_svg(create_article, content_type, uploads):
    server = MastodonServer([])
    article = create_article(image_url="https://example.com/a.jpg")

    post_articles(connect(server), web(content_type), [article], limit=1)

    assert (len(server.posted), server.uploads) == (1, uploads)


@pytest.mark.parametrize("failure", [503, None])
@pytest.mark.parametrize(
    "endpoint",
    [
        ("GET", "/api/v1/instance/"),
        ("GET", "/api/v2/instance/"),
        ("GET", "/api/v1/accounts/verify_credentials"),
        ("GET", "/api/v1/accounts/1/statuses"),
        ("POST", "/api/v2/media"),
        ("POST", "/api/v1/statuses"),
    ],
)
def test_failed_request_is_retried(create_article, endpoint, failure):
    server = MastodonServer([])
    server.failures[endpoint] = [failure]
    article = create_article(image_url="https://example.com/a.webp")

    post_articles(connect(server), web(), [article], limit=1)

    assert server.failures[endpoint] == []
    assert len(server.posted) == 1
    assert all(b"image" in body for body in server.upload_bodies)


@pytest.mark.parametrize("failure", [503, None])
def test_failed_upload_of_edited_picture_is_retried(create_article, tmp_path, failure):
    path = tmp_path / "a.webp"
    path.write_bytes(b"edited")
    server = MastodonServer([])
    server.failures["POST", "/api/v2/media"] = [failure]
    article = create_article(image_url="https://example.com/a.webp", image_path=path)

    post_articles(connect(server), failing_web(), [article], limit=1)

    assert server.failures["POST", "/api/v2/media"] == []
    assert b"edited" in server.upload_bodies[-1]
    assert server.posted_media_ids == [["3000"]]


def test_failed_next_page_of_statuses_is_retried(create_article):
    article = create_article("old")
    server = MastodonServer(
        [f"https://example.com/{i}" for i in range(90)] + [article.url]
    )
    server.failures["GET", "/api/v1/accounts/1/statuses"] = [200, 503]

    post_articles(connect(server), web(), [article], limit=1)

    assert server.posted == []


def test_different_articles_are_not_taken_for_retries(create_article):
    server = MastodonServer([])

    articles = [create_article("a"), create_article("b")]
    post_articles(connect(server), web(), articles, limit=2)

    assert len(server.posted) == 2


@pytest.mark.parametrize(
    ("status_code", "error", "attempts"),
    [(503, MastodonServerError, 3), (422, MastodonAPIError, 1)],
)
def test_persistent_or_client_error_fails(create_article, status_code, error, attempts):
    endpoint = ("POST", "/api/v1/statuses")
    server = MastodonServer([])
    server.failures[endpoint] = [status_code] * 5

    with pytest.raises(error):
        post_articles(connect(server), web(), [create_article()], limit=1)

    assert len(server.failures[endpoint]) == 5 - attempts
    assert server.posted == []


@pytest.mark.parametrize("path", ["/api/v1/instance/", "/api/v2/instance/"])
def test_unknown_version_of_mastodon_is_an_error(create_article, path):
    server = MastodonServer([])
    server.failures["GET", path] = [503] * 5
    article = create_article(image_url="https://example.com/a.webp")

    with pytest.raises(MastodonVersionError):
        post_articles(connect(server), web(), [article], limit=1)

    assert len(server.failures["GET", path]) == 2
    assert (server.posted, server.uploads) == ([], 0)


def test_edited_picture_is_uploaded_from_disk(create_article, tmp_path):
    path = tmp_path / "a.webp"
    path.write_bytes(b"edited")
    server = MastodonServer([])
    article = create_article(image_url="https://example.com/a.webp", image_path=path)

    post_articles(connect(server), failing_web(), [article], limit=1)

    assert (len(server.posted), server.uploads) == (1, 1)
    assert b"edited" in server.upload_bodies[0]
    assert b"image/webp" in server.upload_bodies[0]
    assert server.posted_media_ids == [["3000"]]


def test_missing_edited_picture_is_an_error(create_article, tmp_path):
    server = MastodonServer([])
    article = create_article(
        image_url="https://example.com/a.webp", image_path=tmp_path / "missing.webp"
    )

    with pytest.raises(FileNotFoundError):
        post_articles(connect(server), failing_web(), [article], limit=1)
    assert (server.posted, server.uploads) == ([], 0)


def test_unexpected_image_type_is_an_error(create_article):
    server = MastodonServer([])
    article = create_article(image_url="https://example.com/a.jpg")

    with pytest.raises(ValueError, match="text/html"):
        post_articles(connect(server), web("text/html"), [article], limit=1)
    assert server.posted == []


def test_choose_articles_takes_oldest_unposted(create_article):
    a, b, c, d = (create_article(slug, day) for day, slug in enumerate("abcd", 1))

    assert choose_articles([d, b, a, c], {a.url}, limit=2) == [b, c]


def test_extract_links():
    html = (
        '<p><a href="https://a.example/1">1</a> <a href="https://b.example">2</a></p>'
    )

    assert extract_links(html) == {"https://a.example/1", "https://b.example"}


def test_format_status(create_article):
    article = create_article(tags=["Názory zastupitelů"])

    assert format_status(article) == (
        "Title a — https://example.com/a\n\n#nazoryzastupitelu #praha3 #zizkov #zpravy"
    )


def test_format_status_does_not_repeat_hashtags(create_article):
    article = create_article(tags=["Praha 3", "dpp"])

    assert format_status(article).endswith("\n\n#praha3 #dpp #zizkov #zpravy")
