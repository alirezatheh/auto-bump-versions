"""Unit tests for `ValidateVersionsQueryHandler`."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from auto_bump_versions.application.interfaces.github_release_gateway import (
    IGitHubReleaseGateway,
)
from auto_bump_versions.application.queries.validate_versions_query import (
    ValidateVersionsQuery,
    ValidateVersionsQueryHandler,
)
from auto_bump_versions.domain.exceptions import (
    ChangelogError,
    VersionValidationError,
)


def test_validate_versions_query_handler_succeeds_when_versions_match(
    tmp_path: Path,
    sample_changelog_text: str,
) -> None:
    """Validate matching local and remote versions with inferred target."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(sample_changelog_text, encoding="utf-8")
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = "v1.2.0"
    handler = ValidateVersionsQueryHandler(github_gateway=gateway)

    result = handler.handle(
        ValidateVersionsQuery(
            repository="octo/demo",
            token="gh-token",
            changelog_path=changelog,
        )
    )

    assert result.local_version == "1.2.0"
    assert result.remote_version == "1.2.0"
    assert result.target_version == "1.3.0"
    gateway.get_latest_release_tag.assert_called_once_with(
        repository="octo/demo",
        token="gh-token",
    )


def test_validate_versions_query_handler_rejects_missing_changelog(
    tmp_path: Path,
) -> None:
    """Raise `ChangelogError` when the changelog path does not exist."""
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    handler = ValidateVersionsQueryHandler(github_gateway=gateway)

    with pytest.raises(ChangelogError, match="not found"):
        handler.handle(
            ValidateVersionsQuery(
                repository="octo/demo",
                token="gh-token",
                changelog_path=tmp_path / "missing.md",
            )
        )


def test_validate_versions_query_handler_rejects_mismatched_remote_version(
    tmp_path: Path,
    sample_changelog_text: str,
) -> None:
    """Propagate `VersionValidationError` when remote tag differs."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(sample_changelog_text, encoding="utf-8")
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = "v1.1.0"
    handler = ValidateVersionsQueryHandler(github_gateway=gateway)

    with pytest.raises(VersionValidationError, match="does not match"):
        handler.handle(
            ValidateVersionsQuery(
                repository="octo/demo",
                token="gh-token",
                changelog_path=changelog,
                new_version="1.3.0",
            )
        )
