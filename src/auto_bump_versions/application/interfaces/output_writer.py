"""Abstract port for emitting GitHub Actions step outputs."""

from abc import ABC, abstractmethod


class IOutputWriter(ABC):
    """Port abstracting key-value step output emission."""

    @abstractmethod
    def write_output(self, name: str, value: str) -> None:
        """Record output `name` with `value` for downstream workflow steps.

        Args:
            name: Output key name.
            value: Output string value.
        """
