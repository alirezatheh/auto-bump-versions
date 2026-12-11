"""Unit tests for `BumpVerService`."""

import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from auto_bump_versions.domain.exceptions import (
    VersionSyncError,
    VersionValidationError,
)
from auto_bump_versions.infrastructure.services.bumpver_service import BumpVerService


def test_bumpver_service_invokes_python_module_with_canonical_version(
    tmp_path: Path,
) -> None:
    """Run `python -m bumpver update --no-fetch --no-commit --set-version`."""
    service = BumpVerService()
    completed = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")

    with patch("subprocess.run", return_value=completed) as run_mock:
        service.sync_version("v1.5.0", tmp_path)

    run_mock.assert_called_once_with(
        [
            sys.executable,
            "-m",
            "bumpver",
            "update",
            "--no-fetch",
            "--no-commit",
            "--set-version",
            "1.5.0",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )


def test_bumpver_service_raises_on_nonzero_exit_os_error_or_bad_version(
    tmp_path: Path,
) -> None:
    """Wrap BumpVer process failures and reject malformed SemVer input."""
    service = BumpVerService()

    with pytest.raises(VersionValidationError):
        service.sync_version("bad-version", tmp_path)

    failed = subprocess.CompletedProcess(
        args=[], returncode=1, stdout="", stderr="missing config"
    )
    with patch("subprocess.run", return_value=failed):
        with pytest.raises(VersionSyncError, match="missing config"):
            service.sync_version("1.5.0", tmp_path)

    with patch("subprocess.run", side_effect=OSError("spawn failed")):
        with pytest.raises(VersionSyncError, match="Unable to launch"):
            service.sync_version("1.5.0", tmp_path)
