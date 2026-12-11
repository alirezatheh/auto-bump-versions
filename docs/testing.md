# Testing Guide

`auto-bump-versions` maintains 100% line and branch coverage across `src/auto_bump_versions/` with fast, deterministic unit and integration suites.

---

## Suite Structure
`tests/units/` and `tests/integration/` mirror `src/auto_bump_versions/` directory by directory (`domain/`, `application/`, `infrastructure/`, `presentation/`). `local/precommit/check_test_layout.py` enforces this mapping on every commit.

- **`tests/units/`**: Pure unit tests for SemVer parsing, Keep a Changelog parsing/inference/rewriting, AST architecture boundaries, `Mediator`, `DIContainer`, isolated handlers, adapters, facade, and CLI error handling.
- **`tests/integration/`**: End-to-end tests exercising real `CHANGELOG.md` files, real local HTTP servers simulating the GitHub Releases REST API, real `GITHUB_OUTPUT` files, real BumpVer updates in temporary directories, and Typer `CliRunner` invocations.

Do not add `@pytest.mark.integration` manually; `tests/conftest.py` attaches it automatically to every test under `tests/integration/`.

---

## Conventions
- Write plain module-level pytest functions using Arrange, Act, Assert structure (never `class Test...` containers).
- Do not write hand-written fake or stub classes; use real files, local HTTP servers, or `unittest.mock.MagicMock(spec=...)` via `override_dependencies` at application interfaces.
- Keep every test under `TEST_BUDGET_SECONDS` (`4`s default).
- Run the full gate locally with:

```bash
.venv/bin/pytest --cov --cov-report=term-missing --cov-fail-under=100 --enforce-test-budget
```
