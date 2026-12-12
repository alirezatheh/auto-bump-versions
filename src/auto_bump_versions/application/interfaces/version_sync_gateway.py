"""Abstract port for synchronizing version strings in project files."""

from abc import ABC, abstractmethod
from pathlib import Path


class IVersionSyncGateway(ABC):
    """Port abstracting external version synchronization tools."""

    @abstractmethod
    def sync_version(self, new_version: str, working_dir: Path) -> None:
        """Synchronize `new_version` across configured project files.

        Args:
            new_version: Canonical `MAJOR.MINOR.PATCH` version string.
            working_dir: Project root containing BumpVer configuration.
        """
