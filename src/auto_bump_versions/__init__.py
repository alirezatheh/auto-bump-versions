"""Public package exports for `auto-bump-versions`."""

from auto_bump_versions.domain.exceptions import (
    AutoBumpVersionsError,
    ChangelogError,
    GitHubReleaseError,
    VersionSyncError,
    VersionValidationError,
)
from auto_bump_versions.domain.models import (
    BumpResult,
    ChangelogRelease,
    ParsedChangelog,
    SemanticVersion,
    ValidationResult,
)
from auto_bump_versions.presentation.cli import APP_VERSION
from auto_bump_versions.presentation.facade import bump_versions, validate_versions

__version__ = APP_VERSION

__all__ = [
    "__version__",
    "AutoBumpVersionsError",
    "BumpResult",
    "ChangelogError",
    "ChangelogRelease",
    "GitHubReleaseError",
    "ParsedChangelog",
    "SemanticVersion",
    "ValidationResult",
    "VersionSyncError",
    "VersionValidationError",
    "bump_versions",
    "validate_versions",
]
