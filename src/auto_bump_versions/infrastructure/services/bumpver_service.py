"""BumpVer subprocess adapter implementing `IVersionSyncGateway`."""

import subprocess  # nosec B404
import sys
from pathlib import Path

from auto_bump_versions.application.interfaces.version_sync_gateway import (
    IVersionSyncGateway,
)
from auto_bump_versions.domain.exceptions import VersionSyncError
from auto_bump_versions.domain.models import SemanticVersion


class BumpVerService(IVersionSyncGateway):
    """Synchronize project files using `python -m bumpver update`."""

    def sync_version(self, new_version: str, working_dir: Path) -> None:
        """Implementation of abstract method."""
        canonical = SemanticVersion.parse(new_version).format()
        command = [
            sys.executable,
            "-m",
            "bumpver",
            "update",
            "--no-fetch",
            "--no-commit",
            "--set-version",
            canonical,
        ]
        try:
            result = subprocess.run(  # nosec B603
                command,
                cwd=working_dir,
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as exc:
            raise VersionSyncError(
                f"Unable to launch bumpver in '{working_dir}': {exc}"
            ) from exc

        if result.returncode != 0:
            details = (result.stderr or result.stdout).strip()
            raise VersionSyncError(
                f"BumpVer exited with code {result.returncode}: {details}"
            )
