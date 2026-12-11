"""Pure Keep a Changelog parsing, SemVer inference, validation, and editing."""

import re
from datetime import date

from auto_bump_versions.domain.exceptions import (
    ChangelogError,
    VersionValidationError,
)
from auto_bump_versions.domain.models import (
    ChangelogRelease,
    ParsedChangelog,
    SemanticVersion,
    ValidationResult,
)

_UNRELEASED_HEADING_RE = re.compile(r"^##\s+\[?unreleased\]?\s*$", re.IGNORECASE)
_RELEASE_HEADING_RE = re.compile(
    r"^##\s+\[?([vV]?(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))\]?"
    r"(?:\s*-\s*(\d{4}-\d{2}-\d{2}))?\s*$"
)
_SUBSECTION_HEADING_RE = re.compile(r"^###\s+([A-Za-z]+)\s*$")
_REFERENCE_LINK_RE = re.compile(r"^\[([^\]]+)\]:\s*(\S+)\s*$")
_UNRELEASED_COMPARE_RE = re.compile(
    r"^(?P<base>https?://\S+?)/compare/(?P<prefix>[vV]?)(?P<prev>\S+?)\.\.\.HEAD$"
)
_KNOWN_SUBSECTIONS = frozenset(
    {"added", "changed", "deprecated", "removed", "fixed", "security"}
)
_MAJOR_TRIGGER_SUBSECTIONS = frozenset({"changed", "removed"})
_MINOR_TRIGGER_SUBSECTIONS = frozenset({"added", "changed", "deprecated", "removed"})


def _freeze_sections(raw_sections: dict[str, list[str]]) -> dict[str, tuple[str, ...]]:
    """Freeze collected subsection bullets, omitting empty subsections."""
    return {name: tuple(entries) for name, entries in raw_sections.items() if entries}


def parse_changelog(content: str) -> ParsedChangelog:
    """Parse a Keep a Changelog Markdown document.

    Args:
        content: Raw UTF-8 text of `CHANGELOG.md`.

    Returns:
        `ParsedChangelog` containing `[Unreleased]` entries and ordered
        `ChangelogRelease` records.

    Raises:
        ChangelogError: When the changelog has no `## [Unreleased]` heading.
    """
    lines = content.splitlines()
    found_unreleased = False
    in_unreleased = False
    unreleased_raw: dict[str, list[str]] = {}
    releases: list[ChangelogRelease] = []
    current_release_version: str | None = None
    current_release_date: str | None = None
    current_release_raw: dict[str, list[str]] = {}
    current_subsection: str | None = None

    def _flush_release() -> None:
        if current_release_version is not None:
            releases.append(
                ChangelogRelease(
                    version=current_release_version,
                    release_date=current_release_date,
                    sections=_freeze_sections(current_release_raw),
                )
            )

    for line in lines:
        stripped = line.strip()
        if _REFERENCE_LINK_RE.match(stripped):
            _flush_release()
            current_release_version = None
            in_unreleased = False
            current_subsection = None
            continue

        if _UNRELEASED_HEADING_RE.match(stripped):
            _flush_release()
            current_release_version = None
            found_unreleased = True
            in_unreleased = True
            current_subsection = None
            continue

        release_match = _RELEASE_HEADING_RE.match(stripped)
        if release_match is not None:
            _flush_release()
            in_unreleased = False
            current_release_version = SemanticVersion.parse(
                release_match.group(1)
            ).format()
            current_release_date = release_match.group(2)
            current_release_raw = {}
            current_subsection = None
            continue

        subsection_match = _SUBSECTION_HEADING_RE.match(stripped)
        if subsection_match is not None and (
            in_unreleased or current_release_version is not None
        ):
            name = subsection_match.group(1).lower()
            current_subsection = name if name in _KNOWN_SUBSECTIONS else None
            continue

        if current_subsection is not None and stripped.startswith(("- ", "* ")):
            entry = stripped[2:].strip()
            target = unreleased_raw if in_unreleased else current_release_raw
            target.setdefault(current_subsection, []).append(entry)

    _flush_release()

    if not found_unreleased:
        raise ChangelogError(
            "Changelog is missing an '## [Unreleased]' section heading."
        )

    return ParsedChangelog(
        unreleased_sections=_freeze_sections(unreleased_raw),
        releases=tuple(releases),
    )


def get_latest_version(content: str) -> str | None:
    """Return the newest released semantic version in `content`, or `None`.

    Args:
        content: Raw UTF-8 text of `CHANGELOG.md`.

    Returns:
        Canonical `MAJOR.MINOR.PATCH` string for the latest release, or `None`
        when no released version exists yet.
    """
    parsed = parse_changelog(content)
    if not parsed.releases:
        return None
    return parsed.releases[0].version


def guess_next_version(
    current_version: str | None,
    unreleased_sections: dict[str, tuple[str, ...]],
) -> str:
    """Infer the next semantic version from `[Unreleased]` subsections.

    Applies Keep a Changelog and SemVer 2.0.0 progression rules:
    - At least one non-empty Keep a Changelog subsection is required.
    - When `major >= 1`, `changed` or `removed` bumps major; `added` or
      `deprecated` bumps minor; `fixed` or `security` bumps patch.
    - When `major == 0` (initial development), `added`, `changed`,
      `deprecated`, or `removed` bumps minor; `fixed` or `security` bumps
      patch.

    Args:
        current_version: Current latest released version, or `None` before the
            first release.
        unreleased_sections: Mapping of lowercase Keep a Changelog subsection
            names to their bullet entries.

    Returns:
        Inferred `MAJOR.MINOR.PATCH` version string.

    Raises:
        ChangelogError: When `unreleased_sections` contains no entries.
    """
    active = {
        name.lower()
        for name, items in unreleased_sections.items()
        if name.lower() in _KNOWN_SUBSECTIONS and items
    }
    if not active:
        raise ChangelogError(
            "Cannot infer next version because [Unreleased] has no entries."
        )

    base = (
        SemanticVersion.parse(current_version)
        if current_version is not None
        else SemanticVersion(0, 0, 0)
    )

    if base.major >= 1 and (active & _MAJOR_TRIGGER_SUBSECTIONS):
        return base.bump_major().format()
    if active & _MINOR_TRIGGER_SUBSECTIONS:
        return base.bump_minor().format()
    return base.bump_patch().format()


def resolve_target_version(
    content: str,
    new_version: str | None = None,
) -> str:
    """Resolve explicit `new_version` or infer it from `content`.

    Args:
        content: Raw UTF-8 text of `CHANGELOG.md`.
        new_version: Optional explicit target version string.

    Returns:
        Canonical `MAJOR.MINOR.PATCH` target version string.
    """
    parsed = parse_changelog(content)
    current = parsed.releases[0].version if parsed.releases else None
    if new_version is not None and new_version.strip():
        return SemanticVersion.parse(new_version).format()
    return guess_next_version(current, parsed.unreleased_sections)


def validate_version_progression(
    local_version: str | None,
    remote_version: str | None,
    target_version: str,
) -> ValidationResult:
    """Validate that local, remote, and target versions form a valid release.

    Args:
        local_version: Latest version in `CHANGELOG.md`, or `None`.
        remote_version: Latest GitHub release version, or `None`.
        target_version: Proposed release version.

    Returns:
        Normalized `ValidationResult`.

    Raises:
        VersionValidationError: When local and remote versions diverge or
            `target_version` is not strictly greater than `local_version`.
    """
    target = SemanticVersion.parse(target_version)
    local = SemanticVersion.parse(local_version) if local_version is not None else None
    remote = (
        SemanticVersion.parse(remote_version) if remote_version is not None else None
    )

    if local != remote:
        raise VersionValidationError(
            f"Local changelog version ({local.format() if local else 'none'}) "
            "does not match latest GitHub release "
            f"({remote.format() if remote else 'none'})."
        )

    if local is not None and target <= local:
        raise VersionValidationError(
            f"Target version ({target.format()}) must be strictly greater "
            f"than current version ({local.format()})."
        )

    return ValidationResult(
        local_version=local.format() if local is not None else None,
        remote_version=remote.format() if remote is not None else None,
        target_version=target.format(),
    )


def _update_reference_links(
    lines: list[str],
    previous_version: str | None,
    new_version: str,
) -> list[str]:
    """Update Keep a Changelog footer comparison links when present."""
    updated: list[str] = []
    for line in lines:
        link_match = _REFERENCE_LINK_RE.match(line.strip())
        if link_match is not None and link_match.group(1).lower() == "unreleased":
            compare_match = _UNRELEASED_COMPARE_RE.match(link_match.group(2))
            if compare_match is not None:
                base = compare_match.group("base")
                prefix = compare_match.group("prefix")
                updated.append(
                    f"[{link_match.group(1)}]:"
                    f" {base}/compare/{prefix}{new_version}...HEAD"
                )
                if previous_version is not None:
                    updated.append(
                        f"[{new_version}]: {base}/compare/"
                        f"{prefix}{previous_version}...{prefix}{new_version}"
                    )
                else:
                    updated.append(
                        f"[{new_version}]: {base}/releases/tag/{prefix}{new_version}"
                    )
                continue
        updated.append(line)
    return updated


def release_changelog(
    content: str,
    new_version: str,
    release_date: date | None = None,
) -> str:
    """Promote `[Unreleased]` entries in `content` to `new_version`.

    Args:
        content: Raw UTF-8 text of `CHANGELOG.md`.
        new_version: Target semantic version string.
        release_date: Release date stamped on the heading; defaults to today.

    Returns:
        Updated Markdown document with trailing newline preserved.

    Raises:
        ChangelogError: When `[Unreleased]` has no entries or is missing.
        VersionValidationError: When `new_version` is invalid or not strictly
            greater than the existing latest release version.
    """
    parsed = parse_changelog(content)
    if not parsed.unreleased_sections:
        raise ChangelogError(
            "Cannot release version because [Unreleased] has no entries."
        )

    target = SemanticVersion.parse(new_version)
    previous_version = parsed.releases[0].version if parsed.releases else None
    if previous_version is not None:
        previous = SemanticVersion.parse(previous_version)
        if target <= previous:
            raise VersionValidationError(
                f"Target version ({target.format()}) must be strictly greater "
                f"than current version ({previous.format()})."
            )

    effective_date = release_date if release_date is not None else date.today()
    heading = f"## [{target.format()}] - {effective_date.isoformat()}"

    lines = content.splitlines()
    unreleased_index = next(
        index
        for index, line in enumerate(lines)
        if _UNRELEASED_HEADING_RE.match(line.strip())
    )

    body_start = unreleased_index + 1
    while body_start < len(lines) and lines[body_start].strip() == "":
        body_start += 1

    rebuilt = [
        *lines[: unreleased_index + 1],
        "",
        heading,
        "",
        *lines[body_start:],
    ]
    rebuilt = _update_reference_links(rebuilt, previous_version, target.format())
    return "\n".join(rebuilt) + "\n"
