"""Unit tests for `GitHubReleaseService`."""

from unittest.mock import patch

import httpx
import pytest

from auto_bump_versions.domain.exceptions import GitHubReleaseError
from auto_bump_versions.infrastructure.services.github_release_service import (
    GitHubReleaseService,
)


def _mock_response(status_code: int, body: bytes) -> httpx.Response:
    """Build a real `httpx.Response` bound to a request."""
    request = httpx.Request(
        "GET", "https://api.github.com/repos/octo/demo/releases/latest"
    )
    return httpx.Response(status_code=status_code, content=body, request=request)


def test_github_release_service_fetches_latest_tag_with_auth_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fetch `tag_name` using `GITHUB_API_URL` and bearer token."""
    monkeypatch.setenv("GITHUB_API_URL", "https://ghe.example.test/api/v3/")
    service = GitHubReleaseService(timeout_seconds=10.0)
    response = _mock_response(200, b'{"tag_name": " v1.4.0 "}')

    with patch("httpx.get", return_value=response) as get_mock:
        tag = service.get_latest_release_tag("octo/demo", "gh-token")

    assert tag == "v1.4.0"
    get_mock.assert_called_once()
    called_url = get_mock.call_args.args[0]
    called_headers = get_mock.call_args.kwargs["headers"]
    assert (
        called_url == "https://ghe.example.test/api/v3/repos/octo/demo/releases/latest"
    )
    assert called_headers["Authorization"] == "Bearer gh-token"


def test_github_release_service_returns_none_on_404_and_omits_empty_token() -> None:
    """Return `None` when repository has no published releases (HTTP 404)."""
    service = GitHubReleaseService(api_base_url="https://api.example.test/")
    response = _mock_response(404, b'{"message": "Not Found"}')

    with patch("httpx.get", return_value=response) as get_mock:
        tag = service.get_latest_release_tag("octo/demo", "   ")

    assert tag is None
    assert "Authorization" not in get_mock.call_args.kwargs["headers"]


@pytest.mark.parametrize("repository", ["", "only-owner", "a/b/c"])
def test_github_release_service_rejects_malformed_repository(repository: str) -> None:
    """Reject repository strings not matching `owner/repo`."""
    service = GitHubReleaseService()

    with pytest.raises(GitHubReleaseError, match="Invalid repository"):
        service.get_latest_release_tag(repository, "gh-token")


def test_github_release_service_wraps_transport_http_and_payload_errors() -> None:
    """Raise `GitHubReleaseError` on transport, HTTP, JSON, or tag errors."""
    service = GitHubReleaseService(api_base_url="https://api.example.test")

    with patch("httpx.get", side_effect=httpx.ConnectError("offline")):
        with pytest.raises(GitHubReleaseError, match="Failed to query"):
            service.get_latest_release_tag("octo/demo", "gh-token")

    with patch("httpx.get", return_value=_mock_response(500, b"boom")):
        with pytest.raises(GitHubReleaseError, match="HTTP 500"):
            service.get_latest_release_tag("octo/demo", "gh-token")

    with patch("httpx.get", return_value=_mock_response(200, b"not-json")):
        with pytest.raises(GitHubReleaseError, match="invalid JSON"):
            service.get_latest_release_tag("octo/demo", "gh-token")

    with patch("httpx.get", return_value=_mock_response(200, b'{"tag_name": ""}')):
        with pytest.raises(GitHubReleaseError, match="lacked 'tag_name'"):
            service.get_latest_release_tag("octo/demo", "gh-token")
