"""Unit tests for `GitHubOutputService`."""

from pathlib import Path

import pytest

from auto_bump_versions.infrastructure.services.github_output_service import (
    GitHubOutputService,
)


def test_github_output_service_writes_single_and_multiline_entries(
    tmp_path: Path,
) -> None:
    """Append `name=value` and delimiter-framed multiline entries safely."""
    output_file = tmp_path / "github_output.txt"
    service = GitHubOutputService(output_file=output_file)

    service.write_output("new-version", "1.3.0")
    service.write_output("notes", "line 1\nline 2")

    written = output_file.read_text(encoding="utf-8")
    assert "new-version=1.3.0\n" in written
    assert "notes<<EOF_" in written
    assert "line 1\nline 2\n" in written


def test_github_output_service_resolves_env_var_and_ignores_unset(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Read destination from `GITHUB_OUTPUT` and no-op cleanly when unset."""
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    service = GitHubOutputService()
    service.write_output("new-version", "1.0.0")

    output_file = tmp_path / "env_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))
    service.write_output("new-version", "2.0.0")

    assert output_file.read_text(encoding="utf-8") == "new-version=2.0.0\n"
