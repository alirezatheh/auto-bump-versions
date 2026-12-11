"""Immutable domain models for semantic versions, changelogs, and results."""

import re
from dataclasses import dataclass
from pathlib import Path

from auto_bump_versions.domain.exceptions import VersionValidationError

_SEMVER_PATTERN = re.compile(r"^[vV]?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")


@dataclass(frozen=True, order=True)
class SemanticVersion:
    """Normalized `MAJOR.MINOR.PATCH` semantic version value object."""

    major: int
    minor: int
    patch: int

    @classmethod
    def parse(cls, raw: str) -> "SemanticVersion":
        """Parse and validate a semantic version string.

        Accepts an optional leading `v` or `V` prefix (for example `v1.2.3`).

        Args:
            raw: Raw version string to parse.

        Returns:
            Parsed `SemanticVersion` instance.

        Raises:
            VersionValidationError: When `raw` is not a valid `X.Y.Z` version.
        """
        cleaned = raw.strip()
        match = _SEMVER_PATTERN.match(cleaned)
        if match is None:
            raise VersionValidationError(
                f"Invalid semantic version {raw!r}; expected 'MAJOR.MINOR.PATCH'."
            )
        return cls(
            major=int(match.group(1)),
            minor=int(match.group(2)),
            patch=int(match.group(3)),
        )

    def format(self) -> str:
        """Return the canonical `MAJOR.MINOR.PATCH` representation."""
        return f"{self.major}.{self.minor}.{self.patch}"

    def bump_major(self) -> "SemanticVersion":
        """Return the next major version (`(major + 1).0.0`)."""
        return SemanticVersion(self.major + 1, 0, 0)

    def bump_minor(self) -> "SemanticVersion":
        """Return the next minor version (`major.(minor + 1).0`)."""
        return SemanticVersion(self.major, self.minor + 1, 0)

    def bump_patch(self) -> "SemanticVersion":
        """Return the next patch version (`major.minor.(patch + 1)`)."""
        return SemanticVersion(self.major, self.minor, self.patch + 1)


@dataclass(frozen=True)
class ChangelogRelease:
    """Single released version section parsed from a Keep a Changelog file."""

    version: str
    release_date: str | None
    sections: dict[str, tuple[str, ...]]


@dataclass(frozen=True)
class ParsedChangelog:
    """Structured view of `[Unreleased]` subsections and released versions."""

    unreleased_sections: dict[str, tuple[str, ...]]
    releases: tuple[ChangelogRelease, ...]


@dataclass(frozen=True)
class ValidationResult:
    """Result of validating local, GitHub release, and target versions."""

    local_version: str | None
    remote_version: str | None
    target_version: str


@dataclass(frozen=True)
class BumpResult:
    """Result of bumping `CHANGELOG.md` and optional BumpVer targets."""

    previous_version: str | None
    new_version: str
    changelog_path: Path
    synced_with_bumpver: bool
    dry_run: bool
