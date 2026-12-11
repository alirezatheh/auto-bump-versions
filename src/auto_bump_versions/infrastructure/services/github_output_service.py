"""GitHub Actions step output writer backed by the `GITHUB_OUTPUT` file."""

import os
import secrets
from pathlib import Path

from auto_bump_versions.application.interfaces.output_writer import IOutputWriter


class GitHubOutputService(IOutputWriter):
    """Append key-value outputs safely to the file in `GITHUB_OUTPUT`."""

    def __init__(self, output_file: Path | None = None) -> None:
        self._output_file = output_file

    def _resolve_output_file(self) -> Path | None:
        """Resolve destination path from override or `GITHUB_OUTPUT`."""
        if self._output_file is not None:
            return self._output_file
        raw = os.getenv("GITHUB_OUTPUT", "").strip()
        return Path(raw) if raw else None

    def write_output(self, name: str, value: str) -> None:
        """Implementation of abstract method."""
        target = self._resolve_output_file()
        if target is None:
            return

        if "\n" in value or "\r" in value:
            delimiter = f"EOF_{secrets.token_hex(8)}"
            payload = f"{name}<<{delimiter}\n{value}\n{delimiter}\n"
        else:
            payload = f"{name}={value}\n"

        with target.open("a", encoding="utf-8") as handle:
            handle.write(payload)
