"""Unit tests for the `inject` DI composition root."""

from unittest.mock import MagicMock

import inject

from auto_bump_versions.application.interfaces.github_release_gateway import (
    IGitHubReleaseGateway,
)
from auto_bump_versions.application.interfaces.output_writer import IOutputWriter
from auto_bump_versions.application.interfaces.version_sync_gateway import (
    IVersionSyncGateway,
)
from auto_bump_versions.application.mediator import Mediator
from auto_bump_versions.di import (
    DIContainer,
    create_default_container,
    ensure_configured,
    get_default_container,
    get_mediator,
    override_dependencies,
    register_handlers,
)


def test_default_container_is_cached_and_configures_mediator() -> None:
    """Ensure default container singleton wires `inject` and `Mediator`."""
    inject.clear()
    first = get_default_container()
    second = get_default_container()

    assert first is second
    ensure_configured()
    ensure_configured()
    assert get_mediator() is first.mediator


def test_override_dependencies_replaces_and_restores_bindings() -> None:
    """Temporarily replace interface bindings and restore defaults on exit."""
    custom = DIContainer(
        mediator=register_handlers(Mediator()),
        github_release_gateway=MagicMock(spec=IGitHubReleaseGateway),
        version_sync_gateway=MagicMock(spec=IVersionSyncGateway),
        output_writer=MagicMock(spec=IOutputWriter),
    )

    with override_dependencies(custom) as active:
        assert active is custom
        assert inject.instance(IGitHubReleaseGateway) is custom.github_release_gateway
        assert inject.instance(IVersionSyncGateway) is custom.version_sync_gateway
        assert inject.instance(IOutputWriter) is custom.output_writer

    assert inject.instance(Mediator) is get_default_container().mediator
    assert isinstance(create_default_container(), DIContainer)
