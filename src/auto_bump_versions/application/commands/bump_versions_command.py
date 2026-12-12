"""CQRS command bumping `CHANGELOG.md`, BumpVer, and step outputs."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import inject

from auto_bump_versions.application.commands.base import ICommandHandler
from auto_bump_versions.application.interfaces.output_writer import IOutputWriter
from auto_bump_versions.application.interfaces.version_sync_gateway import (
    IVersionSyncGateway,
)
from auto_bump_versions.application.mediator import Mediator
from auto_bump_versions.domain.changelog_domain_service import (
    get_latest_version,
    release_changelog,
    resolve_target_version,
)
from auto_bump_versions.domain.exceptions import ChangelogError
from auto_bump_versions.domain.models import BumpResult


@dataclass(frozen=True)
class BumpVersionsCommand:
    """Command to bump the changelog, sync BumpVer, and emit output."""

    changelog_path: Path = Path("CHANGELOG.md")
    new_version: str | None = None
    use_bumpver: bool = False
    dry_run: bool = False
    release_date: date | None = None


@Mediator.register
class BumpVersionsCommandHandler(ICommandHandler[BumpVersionsCommand, BumpResult]):
    """Execute changelog release promotion, BumpVer sync, and output."""

    @inject.autoparams()
    def __init__(
        self,
        version_sync: IVersionSyncGateway,
        output_writer: IOutputWriter,
    ) -> None:
        self._version_sync = version_sync
        self._output_writer = output_writer

    def handle(self, command: BumpVersionsCommand) -> BumpResult:
        """Implementation of abstract method."""
        if not command.changelog_path.is_file():
            raise ChangelogError(
                f"Changelog file not found at '{command.changelog_path}'."
            )
        content = command.changelog_path.read_text(encoding="utf-8")
        previous_version = get_latest_version(content)
        target_version = resolve_target_version(content, command.new_version)
        updated_content = release_changelog(
            content=content,
            new_version=target_version,
            release_date=command.release_date,
        )

        synced = False
        if not command.dry_run:
            command.changelog_path.write_text(updated_content, encoding="utf-8")
            if command.use_bumpver:
                working_dir = command.changelog_path.resolve().parent
                self._version_sync.sync_version(
                    new_version=target_version,
                    working_dir=working_dir,
                )
                synced = True

        self._output_writer.write_output("new-version", target_version)
        return BumpResult(
            previous_version=previous_version,
            new_version=target_version,
            changelog_path=command.changelog_path,
            synced_with_bumpver=synced,
            dry_run=command.dry_run,
        )
