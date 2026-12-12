"""Shared pytest configuration, auto-markers, fixtures, and time budget."""

import os
import time
from pathlib import Path
from typing import Any

import pytest

TEST_BUDGET_SECONDS = float(os.getenv("TEST_BUDGET_SECONDS", "4"))
_TESTS_ROOT = Path(__file__).resolve().parent
_INTEGRATION_ROOT = _TESTS_ROOT / "integration"
_SUITE_WIDE_SCOPES = frozenset({"session", "package"})
_TEST_DURATIONS: dict[str, float] = {}
_SHARED_SETUP: dict[str, float] = {}
_RUNNING: dict[str, Any] = {"nodeid": "", "depth": 0}


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register `--enforce-test-budget` CLI option."""
    parser.addoption(
        "--enforce-test-budget",
        action="store_true",
        default=False,
        help=(
            "Fail the run if any test takes longer than "
            f"{TEST_BUDGET_SECONDS:g}s without an @pytest.mark.slow."
        ),
    )


def pytest_configure(config: pytest.Config) -> None:
    """Register `integration` and `slow` pytest markers."""
    config.addinivalue_line(
        "markers",
        "integration: tests exercising multiple components end-to-end "
        "(applied automatically to tests under tests/integration/).",
    )
    config.addinivalue_line(
        "markers",
        f"slow(reason): test excused from the {TEST_BUDGET_SECONDS:g}s budget.",
    )


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Auto-apply `@pytest.mark.integration` to `tests/integration/`."""
    for item in items:
        item_path = Path(str(item.path)).resolve()
        if item_path.is_relative_to(_INTEGRATION_ROOT):
            item.add_marker(pytest.mark.integration)


def pytest_runtest_logstart(
    nodeid: str,
    location: tuple[str, int | None, str],
) -> None:
    """Track the currently running test node ID."""
    del location
    _RUNNING["nodeid"] = nodeid


@pytest.hookimpl(wrapper=True)
def pytest_fixture_setup(
    fixturedef: pytest.FixtureDef[Any],
    request: pytest.FixtureRequest,
) -> Any:
    """Track setup time spent inside session/package fixtures."""
    del request
    outermost = fixturedef.scope in _SUITE_WIDE_SCOPES and not _RUNNING["depth"]
    if outermost:
        _RUNNING["depth"] = 1
    started = time.perf_counter()
    try:
        return (yield)
    finally:
        if outermost:
            _RUNNING["depth"] = 0
            nodeid = _RUNNING["nodeid"]
            _SHARED_SETUP[nodeid] = _SHARED_SETUP.get(nodeid, 0.0) + (
                time.perf_counter() - started
            )


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    """Accumulate test duration for budget reporting."""
    if "slow" in report.keywords:
        return
    _TEST_DURATIONS[report.nodeid] = (
        _TEST_DURATIONS.get(report.nodeid, 0.0) + report.duration
    )


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Report and optionally enforce per-test duration budgets."""
    del exitstatus
    over = sorted(
        (
            (duration - _SHARED_SETUP.get(nodeid, 0.0), nodeid)
            for nodeid, duration in _TEST_DURATIONS.items()
            if duration - _SHARED_SETUP.get(nodeid, 0.0) > TEST_BUDGET_SECONDS
        ),
        reverse=True,
    )
    _TEST_DURATIONS.clear()
    _SHARED_SETUP.clear()
    if not over:
        return

    enforcing = session.config.getoption("--enforce-test-budget")
    reporter = session.config.pluginmanager.getplugin("terminalreporter")
    if reporter is not None:
        reporter.write_sep(
            "=",
            f"{len(over)} test(s) over the {TEST_BUDGET_SECONDS:g}s budget",
            red=enforcing,
            yellow=not enforcing,
        )
        for duration, nodeid in over:
            reporter.write_line(f"{duration:8.2f}s  {nodeid}")
        reporter.write_line(
            "Make them faster, or mark one @pytest.mark.slow('why') to accept the cost."
        )
    if enforcing:
        session.exitstatus = 1


@pytest.fixture
def sample_changelog_text() -> str:
    """Return a canonical Keep a Changelog document with unreleased changes."""
    return (
        "# Changelog\n\n"
        "## [Unreleased]\n\n"
        "### Added\n"
        "- Add dry-run validation flag.\n\n"
        "## [1.2.0] - 2025-05-01\n\n"
        "### Fixed\n"
        "- Fix release parsing edge case.\n\n"
        "[unreleased]: https://github.com/octo/demo/compare/v1.2.0...HEAD\n"
        "[1.2.0]: https://github.com/octo/demo/releases/tag/v1.2.0\n"
    )
