"""CQRS query validating local changelog, GitHub, and target versions."""

from dataclasses import dataclass
from pathlib import Path

import inject

from auto_bump_versions.application.interfaces.github_release_gateway import (
    IGitHubReleaseGateway,
)
from auto_bump_versions.application.mediator import Mediator
from auto_bump_versions.application.queries.base import IQueryHandler
from auto_bump_versions.domain.changelog_domain_service import (
    get_latest_version,
    resolve_target_version,
    validate_version_progression,
)
from auto_bump_versions.domain.exceptions import ChangelogError
from auto_bump_versions.domain.models import ValidationResult


@dataclass(frozen=True)
class ValidateVersionsQuery:
    """Read-only query to verify version parity and monotonic progression."""

    repository: str
    token: str
    changelog_path: Path = Path("CHANGELOG.md")
    new_version: str | None = None


@Mediator.register
class ValidateVersionsQueryHandler(
    IQueryHandler[ValidateVersionsQuery, ValidationResult]
):
    """Validate changelog version against GitHub Releases and target."""

    @inject.autoparams()
    def __init__(self, github_gateway: IGitHubReleaseGateway) -> None:
        self._github_gateway = github_gateway

    def handle(self, query: ValidateVersionsQuery) -> ValidationResult:
        """Implementation of abstract method."""
        if not query.changelog_path.is_file():
            raise ChangelogError(
                f"Changelog file not found at '{query.changelog_path}'."
            )
        content = query.changelog_path.read_text(encoding="utf-8")
        local_version = get_latest_version(content)
        target_version = resolve_target_version(content, query.new_version)
        remote_version = self._github_gateway.get_latest_release_tag(
            repository=query.repository,
            token=query.token,
        )
        return validate_version_progression(
            local_version=local_version,
            remote_version=remote_version,
            target_version=target_version,
        )
