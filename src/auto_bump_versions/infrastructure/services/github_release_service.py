"""GitHub Releases REST API adapter backed by `httpx`."""

import os

import httpx

from auto_bump_versions.application.interfaces.github_release_gateway import (
    IGitHubReleaseGateway,
)
from auto_bump_versions.domain.exceptions import GitHubReleaseError

_DEFAULT_API_BASE_URL = "https://api.github.com"
_DEFAULT_TIMEOUT_SECONDS = 30.0
_HTTP_NOT_FOUND = 404


class GitHubReleaseService(IGitHubReleaseGateway):
    """Fetch the latest GitHub release tag over HTTPS via `httpx`."""

    def __init__(
        self,
        api_base_url: str | None = None,
        timeout_seconds: float = _DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        self._api_base_url = api_base_url
        self._timeout_seconds = timeout_seconds

    def _resolve_base_url(self) -> str:
        """Resolve GitHub API base URL from override or environment."""
        if self._api_base_url is not None:
            return self._api_base_url.rstrip("/")
        env_url = os.getenv("GITHUB_API_URL", _DEFAULT_API_BASE_URL).strip()
        return (env_url or _DEFAULT_API_BASE_URL).rstrip("/")

    def get_latest_release_tag(
        self,
        repository: str,
        token: str,
    ) -> str | None:
        """Implementation of abstract method."""
        repo = repository.strip()
        if "/" not in repo or repo.count("/") != 1:
            raise GitHubReleaseError(
                f"Invalid repository {repository!r}; expected 'owner/repo'."
            )

        url = f"{self._resolve_base_url()}/repos/{repo}/releases/latest"
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token.strip():
            headers["Authorization"] = f"Bearer {token.strip()}"

        try:
            response = httpx.get(
                url,
                headers=headers,
                timeout=self._timeout_seconds,
            )
        except httpx.HTTPError as exc:
            raise GitHubReleaseError(
                f"Failed to query GitHub Releases for '{repo}': {exc}"
            ) from exc

        if response.status_code == _HTTP_NOT_FOUND:
            return None

        if response.is_error:
            raise GitHubReleaseError(
                f"GitHub Releases API returned HTTP {response.status_code} "
                f"for '{repo}'."
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise GitHubReleaseError(
                f"GitHub Releases API returned invalid JSON for '{repo}'."
            ) from exc

        tag_name = payload.get("tag_name") if isinstance(payload, dict) else None
        if not isinstance(tag_name, str) or not tag_name.strip():
            raise GitHubReleaseError(
                f"GitHub Releases API response for '{repo}' lacked 'tag_name'."
            )
        return tag_name.strip()
