"""Unit tests for the Typer CLI presentation layer."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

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
from auto_bump_versions.presentation.cli import APP_VERSION, app, main

_RUNNER = CliRunner()


def test_cli_version_flag_and_main_entrypoint() -> None:
    """Print package version for `--version` and invoke Typer app in `main`."""
    result = _RUNNER.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert f"auto-bump-versions {APP_VERSION}" in result.stdout

    with patch("auto_bump_versions.presentation.cli.app") as app_mock:
        main()
    app_mock.assert_called_once_with()


def test_cli_validate_and_bump_succeed_and_handle_domain_errors(
    tmp_path: Path,
    sample_changelog_text: str,
) -> None:
    """Exercise CLI success and non-zero exit codes on domain failures."""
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
        ok_validate = _RUNNER.invoke(
            app,
            [
                "validate",
                "--repository",
                "octo/demo",
                "--token",
                "gh-token",
                "--changelog",
                str(changelog),
            ],
        )
        ok_dry = _RUNNER.invoke(
            app,
            ["bump", "--changelog", str(changelog), "--dry-run"],
        )
        ok_bump = _RUNNER.invoke(
            app,
            ["bump", "--changelog", str(changelog)],
        )
        bad_validate = _RUNNER.invoke(
            app,
            [
                "validate",
                "--repository",
                "octo/demo",
                "--changelog",
                str(tmp_path / "missing.md"),
            ],
        )
        bad_bump = _RUNNER.invoke(
            app,
            ["bump", "--changelog", str(tmp_path / "missing.md")],
        )

    assert ok_validate.exit_code == 0
    assert "target=1.3.0" in ok_validate.stdout
    assert ok_dry.exit_code == 0
    assert "Dry run: new-version=1.3.0" in ok_dry.stdout
    assert ok_bump.exit_code == 0
    assert "Bumped: new-version=1.3.0" in ok_bump.stdout
    assert bad_validate.exit_code == 1
    assert bad_bump.exit_code == 1
