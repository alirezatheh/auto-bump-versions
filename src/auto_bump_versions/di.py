"""Composition root wiring Clean Architecture layers with `inject`."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import inject

from auto_bump_versions.application.commands.bump_versions_command import (
    BumpVersionsCommand,
    BumpVersionsCommandHandler,
)
from auto_bump_versions.application.interfaces.github_release_gateway import (
    IGitHubReleaseGateway,
)
from auto_bump_versions.application.interfaces.output_writer import IOutputWriter
from auto_bump_versions.application.interfaces.version_sync_gateway import (
    IVersionSyncGateway,
)
from auto_bump_versions.application.mediator import Mediator
from auto_bump_versions.application.queries.validate_versions_query import (
    ValidateVersionsQuery,
    ValidateVersionsQueryHandler,
)
from auto_bump_versions.infrastructure.services.bumpver_service import BumpVerService
from auto_bump_versions.infrastructure.services.github_output_service import (
    GitHubOutputService,
)
from auto_bump_versions.infrastructure.services.github_release_service import (
    GitHubReleaseService,
)


@dataclass
class DIContainer:
    """Explicit container holding interface-to-adapter bindings."""

    mediator: Mediator[Any]
    github_release_gateway: IGitHubReleaseGateway
    version_sync_gateway: IVersionSyncGateway
    output_writer: IOutputWriter


_default_container: DIContainer | None = None


def register_handlers(mediator: Mediator[Any]) -> Mediator[Any]:
    """Register all CQRS command and query handlers on `mediator`.

    Args:
        mediator: Mediator instance to populate.

    Returns:
        The populated `mediator`.
    """
    mediator.register_query_handler(
        ValidateVersionsQuery,
        ValidateVersionsQueryHandler,
    )
    mediator.register_command_handler(
        BumpVersionsCommand,
        BumpVersionsCommandHandler,
    )
    return mediator


def create_default_container() -> DIContainer:
    """Build a fresh `DIContainer` wired with production adapters."""
    return DIContainer(
        mediator=register_handlers(Mediator()),
        github_release_gateway=GitHubReleaseService(),
        version_sync_gateway=BumpVerService(),
        output_writer=GitHubOutputService(),
    )


def get_default_container() -> DIContainer:
    """Return the process-wide default `DIContainer`, creating it lazily."""
    global _default_container
    if _default_container is None:
        _default_container = create_default_container()
    return _default_container


def get_bindings(
    container: DIContainer | None = None,
) -> Callable[[inject.Binder], None]:
    """Create an `inject` binder callback from `container`.

    Args:
        container: Optional container override; uses default when omitted.

    Returns:
        Binder callback passed to `inject.configure` or
        `inject.clear_and_configure`.
    """
    active = container if container is not None else get_default_container()

    def _bind(binder: inject.Binder) -> None:
        binder.bind(Mediator, active.mediator)
        binder.bind(IGitHubReleaseGateway, active.github_release_gateway)
        binder.bind(IVersionSyncGateway, active.version_sync_gateway)
        binder.bind(IOutputWriter, active.output_writer)

    return _bind


def ensure_configured(container: DIContainer | None = None) -> None:
    """Ensure `inject` is configured before dispatching through `Mediator`."""
    if not inject.is_configured():
        inject.configure(get_bindings(container))


def get_mediator() -> Mediator[Any]:
    """Return the active `Mediator` instance, configuring DI if needed."""
    ensure_configured()
    return inject.instance(Mediator)


@contextmanager
def override_dependencies(container: DIContainer) -> Iterator[DIContainer]:
    """Temporarily replace `inject` bindings inside a `with` block.

    Args:
        container: Container whose bindings should be active inside the block.

    Yields:
        The active `container`.
    """
    inject.clear_and_configure(get_bindings(container))
    try:
        yield container
    finally:
        inject.clear_and_configure(get_bindings(get_default_container()))
