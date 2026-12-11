"""Unit tests for the in-process CQRS `Mediator`."""

from dataclasses import dataclass

import pytest

from auto_bump_versions.application.commands.base import ICommand, ICommandHandler
from auto_bump_versions.application.mediator import (
    HandlerAlreadyRegisteredError,
    HandlerNotFoundError,
    Mediator,
)
from auto_bump_versions.application.queries.base import IQuery, IQueryHandler


@dataclass(frozen=True)
class _SampleCommand(ICommand):
    value: int


class _SampleCommandHandler(ICommandHandler[_SampleCommand, int]):
    def handle(self, command: _SampleCommand) -> int:
        """Implementation of abstract method."""
        return command.value * 2


@dataclass(frozen=True)
class _SampleQuery(IQuery):
    text: str


class _SampleQueryHandler(IQueryHandler[_SampleQuery, str]):
    def handle(self, query: _SampleQuery) -> str:
        """Implementation of abstract method."""
        return query.text.upper()


def test_mediator_dispatches_registered_command_and_query() -> None:
    """Execute registered command and query handlers cleanly."""
    mediator: Mediator[object] = Mediator()
    mediator.register_command_handler(_SampleCommand, _SampleCommandHandler)
    mediator.register_query_handler(_SampleQuery, _SampleQueryHandler)

    assert mediator.send(_SampleCommand(21)) == 42
    assert mediator.query(_SampleQuery("ok")) == "OK"


def test_mediator_rejects_duplicate_registrations() -> None:
    """Raise `HandlerAlreadyRegisteredError` on duplicate registrations."""
    mediator: Mediator[object] = Mediator()
    mediator.register_command_handler(_SampleCommand, _SampleCommandHandler)
    mediator.register_query_handler(_SampleQuery, _SampleQueryHandler)

    with pytest.raises(HandlerAlreadyRegisteredError):
        mediator.register_command_handler(_SampleCommand, _SampleCommandHandler)

    with pytest.raises(HandlerAlreadyRegisteredError):
        mediator.register_query_handler(_SampleQuery, _SampleQueryHandler)


def test_mediator_raises_when_handler_missing() -> None:
    """Raise `HandlerNotFoundError` when dispatching unregistered requests."""
    mediator: Mediator[object] = Mediator()

    with pytest.raises(HandlerNotFoundError):
        mediator.send(_SampleCommand(1))

    with pytest.raises(HandlerNotFoundError):
        mediator.query(_SampleQuery("missing"))
