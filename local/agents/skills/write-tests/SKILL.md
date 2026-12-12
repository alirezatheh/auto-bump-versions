---
name: write-tests
description: Add or update tests in auto-bump-versions following repository standards — choosing units vs integration, mirroring src/auto_bump_versions/, writing plain-function AAA tests against real changelogs and local HTTP servers without hand-written doubles, and closing line and branch coverage gaps.
---

# Adding Tests for a Change

Follow [CONTRIBUTING.md](CONTRIBUTING.md), [docs/architecture.md](docs/architecture.md), and [docs/testing.md](docs/testing.md) whenever adding or updating tests. Prefer writing a failing test first so awkward interfaces surface immediately.

---

## Step 1 — Choose the Right Suite
| The test exercises                                                                                             | Suite          |
|----------------------------------------------------------------------------------------------------------------|----------------|
| Pure domain models, AST architecture boundaries, Keep a Changelog parser/rewriter, or isolated handler/adapter | `units/`       |
| End-to-end changelog files, BumpVer sync, local HTTP GitHub API server, `GITHUB_OUTPUT` files, or CLI runs     | `integration/` |

Do not write `@pytest.mark.integration` by hand. `tests/conftest.py` attaches `@pytest.mark.integration` automatically to every test collected under `tests/integration/`.

---

## Step 2 — Place the File Where the Source Lives
`tests/units/` and `tests/integration/` mirror `src/auto_bump_versions/` directory by directory (`domain/`, `application/`, `infrastructure/`, `presentation/`). Only directory structure has to match — file names are free, except a file named `test_<module>.py` must live in the directory matching `<module>.py`.

Check layout at any time with:

```bash
.venv/bin/python local/precommit/check_test_layout.py
```

---

## Step 3 — Write the Test

### Plain Functions, AAA, Descriptive Names
- Write module-level functions only — never use `class Test...` containers.
- Structure every test as Arrange, Act, Assert with clear visual separation.
- Name tests after the scenario and expected behavior (for example `test_guess_next_version_bumps_minor_for_added_section`, not `test_guess_2`).
- Place shared setup in `tests/conftest.py` fixtures rather than class helpers.

### Use Real Files and Servers, Never Hand-Written Doubles
- Drive changelog parsing, version guessing, and rewriting directly with real strings and `tmp_path` files.
- Exercise CLI behavior through Typer's `CliRunner` or `auto_bump_versions.presentation.cli` entrypoints.
- Do not hand-write fake classes (`_Fake*`, `_Stub*`, `Mock*`); use `unittest.mock.MagicMock` via `override_dependencies(DIContainer(...))` only at application interfaces (`IGitHubReleaseGateway`, `IVersionSyncGateway`, `IOutputWriter`) when isolating unit tests from network or subprocess calls.
- Never patch a method of the unit under test to make its own behavior pass.

### Per-Test Time Budget
- Keep every test within `TEST_BUDGET_SECONDS` (`4`s locally, `5`s in CI).
- Only annotate unavoidably slow tests with `@pytest.mark.slow("reason explaining why")` after confirming setup cannot be hoisted into a fixture.

---

## Step 4 — Run Tests, Coverage, Diff Coverage, and Complexity
Run the CI-equivalent suite with branch coverage and per-test budget enforcement:

```bash
.venv/bin/pytest --cov --cov-report=term-missing --cov-fail-under=100 --enforce-test-budget
.venv/bin/python local/devtools/diff_coverage.py --base main
```

Coverage is configured with `branch = true` and `skip_covered = true`, so any file omitted from the table is already at 100%.

When a branch remains uncovered, check whether the code is unreachable dead code before inventing a synthetic test; delete dead code rather than masking it with coverage exclusions.

Optionally inspect cyclomatic complexity hotspots:

```bash
.venv/bin/python local/devtools/complexity_report.py --output .complexity-report
```

---

## Review Checklist
- [ ] Every new or changed behavior has a test that fails without the change
- [ ] Plain module-level functions with no `class Test...` containers
- [ ] AAA structure and descriptive behavior-based names
- [ ] No hand-written fake or stub classes
- [ ] No manual `@pytest.mark.integration` decorators
- [ ] Every test runs within `TEST_BUDGET_SECONDS` (or justifies `@pytest.mark.slow("reason")`)
- [ ] File sits under `tests/units/` or `tests/integration/` mirroring `src/auto_bump_versions/`
- [ ] `.venv/bin/python local/precommit/check_test_layout.py` reports 0 misplaced files
- [ ] `.venv/bin/pytest --cov --cov-report=term-missing --cov-fail-under=100 --enforce-test-budget` passes with 100% line and branch coverage
- [ ] `.venv/bin/python local/devtools/diff_coverage.py --base main` passes
- [ ] `.venv/bin/pre-commit run --all-files` passes cleanly
