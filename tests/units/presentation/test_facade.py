"""Unit tests for public Python facade functions."""

from datetime import date
from pathlib import Path
from unittest.mock import MagicMock

from auto_bump_versions.application.interfaces.github_release_gateway import (
    IGitHubReleaseGateway,
)
from auto_bump_versions.application.interfaces.output_writer import IOutputWriter
from auto_bump_versions.application.interfaces.version_sync_gateway import (
    IVersionSyncGateway,
)
from auto_bump_versions.application.mediator import Mediator
from auto_bump_versions.di import (
    DIContainer,
    override_dependencies,
    register_handlers,
)
from auto_bump_versions.presentation.facade import bump_versions, validate_versions


def test_facade_dispatches_validate_and_bump_through_mediator(
    tmp_path: Path,
    sample_changelog_text: str,
) -> None:
    """Route `validate_versions` and `bump_versions` via DI container."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(sample_changelog_text, encoding="utf-8")
    github_gateway = MagicMock(spec=IGitHubReleaseGateway)
    github_gateway.get_latest_release_tag.return_value = "v1.2.0"
    version_sync = MagicMock(spec=IVersionSyncGateway)
    output_writer = MagicMock(spec=IOutputWriter)
    container = DIContainer(
        mediator=register_handlers(Mediator()),
        github_release_gateway=github_gateway,
        version_sync_gateway=version_sync,
        output_writer=output_writer,
    )

    with override_dependencies(container):
        validation = validate_versions(
            repository="octo/demo",
            token="gh-token",
            changelog_path=changelog,
        )
        bump = bump_versions(
            changelog_path=changelog,
            use_bumpver=False,
            dry_run=False,
            release_date=date(2026, 8, 20),
        )

    assert validation.target_version == "1.3.0"
    assert bump.new_version == "1.3.0"
    output_writer.write_output.assert_called_once_with("new-version", "1.3.0")
