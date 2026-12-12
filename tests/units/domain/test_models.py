"""Unit tests for immutable domain value objects."""

import pytest

from auto_bump_versions.domain.exceptions import VersionValidationError
from auto_bump_versions.domain.models import SemanticVersion


def test_semantic_version_parses_standard_and_prefixed_values() -> None:
    """Parse canonical and `v`-prefixed version strings."""
    plain = SemanticVersion.parse("1.2.3")
    prefixed = SemanticVersion.parse("  v0.10.4  ")
    upper_prefixed = SemanticVersion.parse("V2.0.0")

    assert plain == SemanticVersion(1, 2, 3)
    assert plain.format() == "1.2.3"
    assert prefixed == SemanticVersion(0, 10, 4)
    assert upper_prefixed == SemanticVersion(2, 0, 0)
    assert prefixed < plain < upper_prefixed


@pytest.mark.parametrize("raw", ["", "1.2", "1.2.3.4", "01.2.3", "v1.a.3", "1.2.3-rc1"])
def test_semantic_version_parse_rejects_invalid_strings(raw: str) -> None:
    """Reject malformed or non-three-part semantic version strings."""
    with pytest.raises(VersionValidationError, match="Invalid semantic version"):
        SemanticVersion.parse(raw)


def test_semantic_version_bump_helpers_increment_expected_components() -> None:
    """Verify major, minor, and patch bump methods reset lower segments."""
    base = SemanticVersion(1, 4, 7)

    assert base.bump_major() == SemanticVersion(2, 0, 0)
    assert base.bump_minor() == SemanticVersion(1, 5, 0)
    assert base.bump_patch() == SemanticVersion(1, 4, 8)
