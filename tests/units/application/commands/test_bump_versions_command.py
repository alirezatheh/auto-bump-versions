"""Unit tests for `BumpVersionsCommandHandler`."""

from datetime import date
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from auto_bump_versions.application.commands.bump_versions_command import (
    BumpVersionsCommand,
    BumpVersionsCommandHandler,
)
from auto_bump_versions.application.interfaces.output_writer import IOutputWriter
from auto_bump_versions.application.interfaces.version_sync_gateway import (
    IVersionSyncGateway,
)
from auto_bump_versions.domain.exceptions import ChangelogError


def test_bump_versions_command_rewrites_changelog_syncs_bumpver_and_writes_output(
    tmp_path: Path,
    sample_changelog_text: str,
) -> None:
    """Update changelog on disk, run BumpVer sync, and emit `new-version`."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(sample_changelog_text, encoding="utf-8")
    sync = MagicMock(spec=IVersionSyncGateway)
    writer = MagicMock(spec=IOutputWriter)
    handler = BumpVersionsCommandHandler(version_sync=sync, output_writer=writer)

    result = handler.handle(
        BumpVersionsCommand(
            changelog_path=changelog,
            use_bumpver=True,
            release_date=date(2026, 7, 1),
        )
    )

    assert result.previous_version == "1.2.0"
    assert result.new_version == "1.3.0"
    assert result.synced_with_bumpver is True
    assert result.dry_run is False
    assert "## [1.3.0] - 2026-07-01" in changelog.read_text(encoding="utf-8")
    sync.sync_version.assert_called_once_with(
        new_version="1.3.0",
        working_dir=tmp_path.resolve(),
    )
    writer.write_output.assert_called_once_with("new-version", "1.3.0")


def test_bump_versions_command_skips_bumpver_when_disabled(
    tmp_path: Path,
    sample_changelog_text: str,
) -> None:
    """Update changelog without calling BumpVer when `use_bumpver=False`."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(sample_changelog_text, encoding="utf-8")
    sync = MagicMock(spec=IVersionSyncGateway)
    writer = MagicMock(spec=IOutputWriter)
    handler = BumpVersionsCommandHandler(version_sync=sync, output_writer=writer)

    result = handler.handle(
        BumpVersionsCommand(
            changelog_path=changelog,
            new_version="2.0.0",
            use_bumpver=False,
        )
    )

    assert result.new_version == "2.0.0"
    assert result.synced_with_bumpver is False
    sync.sync_version.assert_not_called()
    writer.write_output.assert_called_once_with("new-version", "2.0.0")


def test_bump_versions_command_dry_run_leaves_file_untouched(
    tmp_path: Path,
    sample_changelog_text: str,
) -> None:
    """Compute version and emit output without writing files in dry run."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(sample_changelog_text, encoding="utf-8")
    sync = MagicMock(spec=IVersionSyncGateway)
    writer = MagicMock(spec=IOutputWriter)
    handler = BumpVersionsCommandHandler(version_sync=sync, output_writer=writer)

    result = handler.handle(
        BumpVersionsCommand(
            changelog_path=changelog,
            use_bumpver=True,
            dry_run=True,
        )
    )

    assert result.new_version == "1.3.0"
    assert result.dry_run is True
    assert result.synced_with_bumpver is False
    assert changelog.read_text(encoding="utf-8") == sample_changelog_text
    sync.sync_version.assert_not_called()
    writer.write_output.assert_called_once_with("new-version", "1.3.0")


def test_bump_versions_command_rejects_missing_changelog(tmp_path: Path) -> None:
    """Raise `ChangelogError` when the changelog path does not exist."""
    sync = MagicMock(spec=IVersionSyncGateway)
    writer = MagicMock(spec=IOutputWriter)
    handler = BumpVersionsCommandHandler(version_sync=sync, output_writer=writer)

    with pytest.raises(ChangelogError, match="not found"):
        handler.handle(BumpVersionsCommand(changelog_path=tmp_path / "missing.md"))
