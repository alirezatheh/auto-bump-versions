"""Unit tests for the in-process CQRS `Mediator`."""

import asyncio
from collections.abc import Generator
from dataclasses import dataclass
from typing import Any

import pytest

from auto_bump_versions.application import mediator as mediator_module
from auto_bump_versions.application.commands.base import ICommandHandler
from auto_bump_versions.application.mediator import (
    HandlerNotFoundError,
    InvalidHandlerError,
    InvalidRequestError,
    Mediator,
    ensure_handlers_registered,
    register_handlers,
)
from auto_bump_versions.application.queries.base import IQueryHandler


@dataclass(frozen=True)
class _SampleCommand:
    value: int


@dataclass(frozen=True)
class _SampleQuery:
    text: str


@dataclass(frozen=True)
class _UnknownRequest:
    pass


@pytest.fixture(autouse=True)
def _restore_handlers() -> Generator[None, None, None]:
    snapshot = dict(mediator_module.__handlers__)
    yield
    mediator_module.__handlers__.clear()
    mediator_module.__handlers__.update(snapshot)


def test_mediator_dispatches_registered_command_and_query() -> None:
    """Execute registered command and query handlers cleanly."""

    @Mediator.register
    class _SampleCommandHandler(ICommandHandler[_SampleCommand, int]):
        def handle(self, command: _SampleCommand) -> int:
            """Implementation of abstract method."""
            return command.value * 2

    @Mediator.register
    class _DuplicateHandler(ICommandHandler[_SampleCommand, int]):
        def handle(self, command: _SampleCommand) -> int:
            """Implementation of abstract method."""
            return 0

    @Mediator.register
    class _AsyncQueryHandler(IQueryHandler[_SampleQuery, Any]):
        async def handle(self, query: _SampleQuery) -> str:
            """Implementation of abstract method."""
            return query.text.upper()

    assert Mediator.registered_handlers()[_SampleCommand] is _SampleCommandHandler
    assert _DuplicateHandler is not _SampleCommandHandler
    assert Mediator.send(_SampleCommand(21)) == 42
    assert asyncio.run(Mediator.send_async(_SampleCommand(21))) == 42
    assert asyncio.run(Mediator.send_async(_SampleQuery("ok"))) == "OK"
    with pytest.raises(InvalidHandlerError):
        Mediator.send(_SampleQuery("ok"))


def test_mediator_validation_and_builtin_registration() -> None:
    """Verify validation errors and built-in handler re-registration."""
    with pytest.raises(InvalidHandlerError):
        Mediator.register("not-a-class")  # type: ignore[type-var]

    class _MissingHandle:
        pass

    class _NonFuncHandle:
        handle = 123

    class _WrongArity:
        def handle(self) -> None:
            return None

    class _UntypedRequest:
        def handle(self, request: Any) -> None:
            del request

    for bad in (_MissingHandle, _NonFuncHandle, _WrongArity, _UntypedRequest):
        with pytest.raises(InvalidHandlerError):
            Mediator.register(bad)

    with pytest.raises(InvalidRequestError):
        Mediator.send(None)

    with pytest.raises(HandlerNotFoundError):
        Mediator.send(_UnknownRequest())

    mediator_module.__handlers__.clear()
    ensure_handlers_registered()
    assert len(Mediator.registered_handlers()) == 2
    register_handlers()
    ensure_handlers_registered()
    assert len(Mediator.registered_handlers()) == 2
