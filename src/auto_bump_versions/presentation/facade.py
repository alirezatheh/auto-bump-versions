"""Public Python facades dispatching through the CQRS mediator."""

from datetime import date
from pathlib import Path
from typing import cast

from auto_bump_versions.application.commands.bump_versions_command import (
    BumpVersionsCommand,
)
from auto_bump_versions.application.queries.validate_versions_query import (
    ValidateVersionsQuery,
)
from auto_bump_versions.di import get_mediator
from auto_bump_versions.domain.models import BumpResult, ValidationResult


def validate_versions(
    repository: str,
    token: str,
    changelog_path: Path = Path("CHANGELOG.md"),
    new_version: str | None = None,
) -> ValidationResult:
    """Validate local changelog, latest GitHub release, and target version.

    Args:
        repository: GitHub repository formatted as `owner/repo`.
        token: GitHub token with release read permission.
        changelog_path: Path to `CHANGELOG.md`.
        new_version: Optional explicit SemVer target; inferred when omitted.

    Returns:
        `ValidationResult` containing normalized versions.
    """
    result = get_mediator().query(
        ValidateVersionsQuery(
            repository=repository,
            token=token,
            changelog_path=changelog_path,
            new_version=new_version,
        )
    )
    return cast(ValidationResult, result)


def bump_versions(
    changelog_path: Path = Path("CHANGELOG.md"),
    new_version: str | None = None,
    use_bumpver: bool = False,
    dry_run: bool = False,
    release_date: date | None = None,
) -> BumpResult:
    """Bump `CHANGELOG.md`, optionally sync BumpVer, and emit `GITHUB_OUTPUT`.

    Args:
        changelog_path: Path to `CHANGELOG.md`.
        new_version: Optional explicit SemVer target; inferred when omitted.
        use_bumpver: Whether to synchronize other files via BumpVer.
        dry_run: When `True`, compute the release without modifying files.
        release_date: Optional explicit release date; defaults to today.

    Returns:
        `BumpResult` describing the performed or simulated bump.
    """
    result = get_mediator().send(
        BumpVersionsCommand(
            changelog_path=changelog_path,
            new_version=new_version,
            use_bumpver=use_bumpver,
            dry_run=dry_run,
            release_date=release_date,
        )
    )
    return cast(BumpResult, result)
