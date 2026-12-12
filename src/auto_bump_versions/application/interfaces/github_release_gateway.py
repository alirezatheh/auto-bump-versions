"""Abstract port for querying the latest release tag from GitHub."""

from abc import ABC, abstractmethod


class IGitHubReleaseGateway(ABC):
    """Port abstracting GitHub Releases API lookup."""

    @abstractmethod
    def get_latest_release_tag(
        self,
        repository: str,
        token: str,
    ) -> str | None:
        """Fetch the latest release tag name for `repository`.

        Args:
            repository: Repository identifier formatted as `owner/repo`.
            token: GitHub API bearer token.

        Returns:
            Latest release tag name (for example `v1.2.3`), or `None` when
            the repository has no published releases yet.
        """
