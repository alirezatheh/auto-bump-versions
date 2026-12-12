"""Public Python facades dispatching through the CQRS mediator."""

from datetime import date
from pathlib import Path

from auto_bump_versions.application.commands.bump_versions_command import (
    BumpVersionsCommand,
)
from auto_bump_versions.application.mediator import (
    Mediator,
    ensure_handlers_registered,
)
from auto_bump_versions.application.queries.validate_versions_query import (
    ValidateVersionsQuery,
)
from auto_bump_versions.di import ensure_configured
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
    ensure_configured()
    ensure_handlers_registered()
    result: ValidationResult = Mediator.send(
        ValidateVersionsQuery(
            repository=repository,
            token=token,
            changelog_path=changelog_path,
            new_version=new_version,
        )
    )
    return result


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
    ensure_configured()
    ensure_handlers_registered()
    result: BumpResult = Mediator.send(
        BumpVersionsCommand(
            changelog_path=changelog_path,
            new_version=new_version,
            use_bumpver=use_bumpver,
            dry_run=dry_run,
            release_date=release_date,
        )
    )
    return result
