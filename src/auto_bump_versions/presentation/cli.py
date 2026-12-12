"""Typer CLI entrypoint for `auto-bump-versions`."""

from pathlib import Path
from typing import Annotated

import typer

from auto_bump_versions.domain.exceptions import AutoBumpVersionsError
from auto_bump_versions.presentation.facade import bump_versions, validate_versions

APP_VERSION = "2.0.0"

app = typer.Typer(
    name="auto-bump-versions",
    help="Validate and bump Keep a Changelog and BumpVer versions.",
    no_args_is_help=True,
    add_completion=False,
)


def _version_callback(value: bool) -> None:
    """Print package version and exit when `--version` is passed."""
    if value:
        typer.echo(f"auto-bump-versions {APP_VERSION}")
        raise typer.Exit()


@app.callback()
def _root_callback(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_version_callback,
            is_eager=True,
            help="Show the auto-bump-versions version and exit.",
        ),
    ] = False,
) -> None:
    """Configure top-level CLI options."""
    del version


@app.command()
def validate(
    repository: Annotated[
        str,
        typer.Option(
            "--repository",
            envvar="GITHUB_REPOSITORY",
            help="GitHub repository in 'owner/repo' format.",
        ),
    ],
    token: Annotated[
        str | None,
        typer.Option(
            "--token",
            envvar="GITHUB_TOKEN",
            help="GitHub token for reading releases.",
        ),
    ] = None,
    changelog: Annotated[
        Path,
        typer.Option(
            "--changelog",
            envvar="AUTO_BUMP_CHANGELOG_PATH",
            help="Path to the Keep a Changelog file.",
        ),
    ] = Path("CHANGELOG.md"),
    new_version: Annotated[
        str | None,
        typer.Option(
            "--new-version",
            envvar="AUTO_BUMP_NEW_VERSION",
            help="Optional explicit semantic version target.",
        ),
    ] = None,
) -> None:
    """Validate local changelog version against GitHub Releases and target."""
    try:
        result = validate_versions(
            repository=repository,
            token=token or "",
            changelog_path=changelog,
            new_version=new_version,
        )
    except AutoBumpVersionsError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(
        f"Validated version progression: local={result.local_version or 'none'} "
        f"remote={result.remote_version or 'none'} target={result.target_version}"
    )


@app.command()
def bump(
    changelog: Annotated[
        Path,
        typer.Option(
            "--changelog",
            envvar="AUTO_BUMP_CHANGELOG_PATH",
            help="Path to the Keep a Changelog file.",
        ),
    ] = Path("CHANGELOG.md"),
    new_version: Annotated[
        str | None,
        typer.Option(
            "--new-version",
            envvar="AUTO_BUMP_NEW_VERSION",
            help="Optional explicit semantic version target.",
        ),
    ] = None,
    use_bumpver: Annotated[
        bool,
        typer.Option(
            "--use-bumpver/--no-use-bumpver",
            envvar="AUTO_BUMP_USE_BUMPVER",
            help="Synchronize version strings in other files via BumpVer.",
        ),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run/--no-dry-run",
            envvar="AUTO_BUMP_DRY_RUN",
            help="Compute next version without modifying files.",
        ),
    ] = False,
) -> None:
    """Bump `CHANGELOG.md`, optionally sync BumpVer, and emit output."""
    try:
        result = bump_versions(
            changelog_path=changelog,
            new_version=new_version,
            use_bumpver=use_bumpver,
            dry_run=dry_run,
        )
    except AutoBumpVersionsError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    mode = "Dry run" if result.dry_run else "Bumped"
    typer.echo(f"{mode}: new-version={result.new_version}")


def main() -> None:
    """Console script entrypoint for `auto-bump-versions`."""
    app()
