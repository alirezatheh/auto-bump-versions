"""Domain exceptions for version validation, changelog parsing, and syncing."""


class AutoBumpVersionsError(Exception):
    """Base exception for all `auto-bump-versions` errors."""


class ChangelogError(AutoBumpVersionsError):
    """Raised when `CHANGELOG.md` is missing, malformed, or lacks changes."""


class VersionValidationError(AutoBumpVersionsError):
    """Raised when local, remote, or target versions fail validation rules."""


class GitHubReleaseError(AutoBumpVersionsError):
    """Raised when querying GitHub Releases fails unexpectedly."""


class VersionSyncError(AutoBumpVersionsError):
    """Raised when synchronizing versions via BumpVer fails."""
