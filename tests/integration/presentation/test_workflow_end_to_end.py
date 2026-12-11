"""End-to-end integration tests with local HTTP server, BumpVer, and CLI."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from typer.testing import CliRunner

from auto_bump_versions.presentation.cli import app

_RUNNER = CliRunner()


def _start_github_server(
    status_code: int,
    payload: dict[str, str],
) -> tuple[HTTPServer, str, threading.Thread]:
    """Start a local HTTP server emulating GitHub Releases REST responses."""

    class _ReleaseHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            del format, args

    server = HTTPServer(("127.0.0.1", 0), _ReleaseHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}", thread


def test_cli_end_to_end_validates_bumps_syncs_bumpver_and_writes_github_output(
    tmp_path: Path,
    sample_changelog_text: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run full validate, bump, BumpVer sync, and output flow end-to-end."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(sample_changelog_text, encoding="utf-8")
    version_file = tmp_path / "version.txt"
    version_file.write_text('version = "1.2.0"\n', encoding="utf-8")
    bumpver_config = tmp_path / "bumpver.toml"
    bumpver_config.write_text(
        "[bumpver]\n"
        'current_version = "1.2.0"\n'
        'version_pattern = "MAJOR.MINOR.PATCH"\n'
        "commit = false\n"
        "tag = false\n\n"
        "[bumpver.file_patterns]\n"
        '"version.txt" = [\n'
        "    'version = \"{version}\"',\n"
        "]\n",
        encoding="utf-8",
    )
    github_output = tmp_path / "github_output.txt"
    server, base_url, thread = _start_github_server(200, {"tag_name": "v1.2.0"})

    try:
        monkeypatch.setenv("GITHUB_API_URL", base_url)
        monkeypatch.setenv("GITHUB_REPOSITORY", "octo/demo")
        monkeypatch.setenv("GITHUB_TOKEN", "integration-token")
        monkeypatch.setenv("GITHUB_OUTPUT", str(github_output))
        monkeypatch.setenv("AUTO_BUMP_CHANGELOG_PATH", str(changelog))
        monkeypatch.setenv("AUTO_BUMP_USE_BUMPVER", "true")

        validate_result = _RUNNER.invoke(app, ["validate"])
        bump_result = _RUNNER.invoke(app, ["bump"])
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    assert validate_result.exit_code == 0
    assert "target=1.3.0" in validate_result.stdout
    assert bump_result.exit_code == 0
    assert "Bumped: new-version=1.3.0" in bump_result.stdout
    assert github_output.read_text(encoding="utf-8") == "new-version=1.3.0\n"
    assert "## [1.3.0] -" in changelog.read_text(encoding="utf-8")
    assert version_file.read_text(encoding="utf-8") == 'version = "1.3.0"\n'


def test_cli_end_to_end_rejects_out_of_sync_github_release(
    tmp_path: Path,
    sample_changelog_text: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fail with exit code 1 when GitHub release lags behind changelog."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(sample_changelog_text, encoding="utf-8")
    server, base_url, thread = _start_github_server(200, {"tag_name": "v1.0.0"})

    try:
        monkeypatch.setenv("GITHUB_API_URL", base_url)
        validate_result = _RUNNER.invoke(
            app,
            [
                "validate",
                "--repository",
                "octo/demo",
                "--token",
                "integration-token",
                "--changelog",
                str(changelog),
            ],
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    assert validate_result.exit_code == 1
    assert "does not match" in validate_result.output
