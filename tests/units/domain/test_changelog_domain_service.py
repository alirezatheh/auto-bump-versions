"""Unit tests for pure Keep a Changelog parsing, inference, and rewriting."""

from datetime import date

import pytest

from auto_bump_versions.domain.changelog_domain_service import (
    get_latest_version,
    guess_next_version,
    parse_changelog,
    release_changelog,
    resolve_target_version,
    validate_version_progression,
)
from auto_bump_versions.domain.exceptions import (
    ChangelogError,
    VersionValidationError,
)


def test_parse_changelog_extracts_unreleased_and_ordered_releases(
    sample_changelog_text: str,
) -> None:
    """Parse unreleased subsections, historical releases, and bullets."""
    parsed = parse_changelog(sample_changelog_text)

    assert parsed.unreleased_sections == {"added": ("Add dry-run validation flag.",)}
    assert len(parsed.releases) == 1
    assert parsed.releases[0].version == "1.2.0"
    assert parsed.releases[0].release_date == "2025-05-01"
    assert parsed.releases[0].sections == {"fixed": ("Fix release parsing edge case.",)}


def test_parse_changelog_ignores_unknown_subsections_and_blank_bullets() -> None:
    """Ignore unknown subsections, blank bullets, and asterisk items."""
    content = (
        "# Changelog\n\n"
        "### Notes\n"
        "- Ignored outside unreleased.\n\n"
        "## [Unreleased]\n\n"
        "### Custom\n"
        "- Ignored custom subsection.\n\n"
        "### Fixed\n"
        "-   \n"
        "* Fix asterisk bullet.\n\n"
        "## [0.1.0]\n"
        "### Added\n"
        "- Initial release.\n"
    )

    parsed = parse_changelog(content)

    assert parsed.unreleased_sections == {"fixed": ("Fix asterisk bullet.",)}
    assert len(parsed.releases) == 1
    assert parsed.releases[0].version == "0.1.0"
    assert parsed.releases[0].release_date is None


def test_parse_changelog_raises_when_unreleased_heading_missing() -> None:
    """Raise `ChangelogError` when `## [Unreleased]` is absent."""
    content = "# Changelog\n\n## [1.0.0] - 2025-01-01\n\n### Added\n- Feature.\n"

    with pytest.raises(ChangelogError, match="Unreleased"):
        parse_changelog(content)


def test_get_latest_version_returns_none_when_no_releases_exist() -> None:
    """Return `None` before any release heading exists."""
    content = "# Changelog\n\n## [Unreleased]\n\n### Added\n- First feature.\n"

    assert get_latest_version(content) is None


def test_get_latest_version_returns_newest_release(sample_changelog_text: str) -> None:
    """Return the newest released version string."""
    assert get_latest_version(sample_changelog_text) == "1.2.0"


@pytest.mark.parametrize(
    ("current", "sections", "expected"),
    [
        (None, {"added": ("Initial API",)}, "0.1.0"),
        (None, {"fixed": ("Initial bugfix",)}, "0.0.1"),
        ("0.2.3", {"changed": ("Breaking pre-1.0 change",)}, "0.3.0"),
        ("0.2.3", {"security": ("Harden parser",)}, "0.2.4"),
        ("1.2.3", {"changed": ("Breaking API change",)}, "2.0.0"),
        ("1.2.3", {"removed": ("Drop Python 3.10",)}, "2.0.0"),
        ("1.2.3", {"added": ("New CLI flag",)}, "1.3.0"),
        ("1.2.3", {"deprecated": ("Old option",)}, "1.3.0"),
        ("1.2.3", {"fixed": ("Bugfix",)}, "1.2.4"),
        ("1.2.3", {"security": ("Token handling",)}, "1.2.4"),
    ],
)
def test_guess_next_version_applies_semver_rules(
    current: str | None,
    sections: dict[str, tuple[str, ...]],
    expected: str,
) -> None:
    """Infer major, minor, or patch bump according to SemVer 2.0.0 rules."""
    assert guess_next_version(current, sections) == expected


def test_guess_next_version_rejects_empty_unreleased_sections() -> None:
    """Raise `ChangelogError` when there are no unreleased entries."""
    with pytest.raises(ChangelogError, match="no entries"):
        guess_next_version("1.0.0", {})


def test_resolve_target_version_uses_explicit_or_inferred_version(
    sample_changelog_text: str,
) -> None:
    """Honor explicit version when provided and infer otherwise."""
    assert resolve_target_version(sample_changelog_text, "v2.0.0") == "2.0.0"
    assert resolve_target_version(sample_changelog_text, "   ") == "1.3.0"
    assert resolve_target_version(sample_changelog_text, None) == "1.3.0"


def test_validate_version_progression_accepts_first_and_subsequent_releases() -> None:
    """Accept initial release parity and strictly newer target versions."""
    initial = validate_version_progression(None, None, "0.1.0")
    subsequent = validate_version_progression("1.2.0", "v1.2.0", "1.3.0")

    assert initial.local_version is None
    assert initial.remote_version is None
    assert initial.target_version == "0.1.0"
    assert subsequent.local_version == "1.2.0"
    assert subsequent.remote_version == "1.2.0"
    assert subsequent.target_version == "1.3.0"


def test_validate_version_progression_rejects_local_remote_mismatch() -> None:
    """Raise `VersionValidationError` when local and GitHub versions differ."""
    with pytest.raises(VersionValidationError, match="does not match"):
        validate_version_progression("1.2.0", "1.1.0", "1.3.0")

    with pytest.raises(VersionValidationError, match="does not match"):
        validate_version_progression("1.2.0", None, "1.3.0")


def test_validate_version_progression_rejects_non_increasing_target() -> None:
    """Raise `VersionValidationError` when target is <= current version."""
    with pytest.raises(VersionValidationError, match="strictly greater"):
        validate_version_progression("1.2.0", "1.2.0", "1.2.0")

    with pytest.raises(VersionValidationError, match="strictly greater"):
        validate_version_progression("1.2.0", "1.2.0", "1.1.9")


def test_release_changelog_promotes_unreleased_and_updates_compare_links(
    sample_changelog_text: str,
) -> None:
    """Insert dated release heading and rewrite GitHub compare footer links."""
    updated = release_changelog(
        sample_changelog_text,
        "1.3.0",
        release_date=date(2026, 6, 15),
    )

    assert "## [Unreleased]\n\n## [1.3.0] - 2026-06-15\n\n### Added\n" in updated
    assert (
        "[unreleased]: https://github.com/octo/demo/compare/v1.3.0...HEAD\n"
        "[1.3.0]: https://github.com/octo/demo/compare/v1.2.0...v1.3.0\n"
        in updated
    )
    assert get_latest_version(updated) == "1.3.0"


def test_release_changelog_handles_first_release_tag_link_and_default_date() -> None:
    """Create initial tag link when no prior release exists."""
    content = (
        "# Changelog\n\n"
        "## [Unreleased]\n"
        "### Added\n"
        "- Initial release feature.\n\n"
        "[unreleased]: https://github.com/octo/demo/compare/0.0.0...HEAD\n"
    )

    updated = release_changelog(content, "0.1.0")

    assert f"## [0.1.0] - {date.today().isoformat()}" in updated
    assert "[unreleased]: https://github.com/octo/demo/compare/0.1.0...HEAD" in updated
    assert "[0.1.0]: https://github.com/octo/demo/releases/tag/0.1.0" in updated


def test_release_changelog_preserves_non_compare_unreleased_reference_link() -> None:
    """Keep `[unreleased]:` footer untouched when it is not a compare URL."""
    content = (
        "# Changelog\n\n"
        "## [Unreleased]\n\n"
        "### Fixed\n"
        "- Fix link.\n\n"
        "[unreleased]: https://github.com/octo/demo/commits/main\n"
    )

    updated = release_changelog(content, "0.0.1", release_date=date(2026, 1, 2))

    assert "[unreleased]: https://github.com/octo/demo/commits/main" in updated


def test_release_changelog_rejects_empty_unreleased_or_stale_version(
    sample_changelog_text: str,
) -> None:
    """Reject releases when `[Unreleased]` is empty or version is not newer."""
    empty_unreleased = (
        "# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2025-01-01\n\n"
        "### Added\n- Done.\n"
    )
    with pytest.raises(ChangelogError, match="no entries"):
        release_changelog(empty_unreleased, "1.1.0")

    with pytest.raises(VersionValidationError, match="strictly greater"):
        release_changelog(sample_changelog_text, "1.2.0")
