<p align="center">
  <img src="docs/assets/social-preview.png" alt="auto-bump-versions — Keep a Changelog and BumpVer SemVer automation" width="100%">
</p>

<h1 align="center">auto-bump-versions</h1>

<p align="center">
  <strong>GitHub Action and Python CLI to validate and bump Keep a Changelog and BumpVer versions safely.</strong>
</p>

<p align="center">
  <a href="https://github.com/alirezatheh/auto-bump-versions/actions/workflows/ci.yml"><img src="https://github.com/alirezatheh/auto-bump-versions/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue.svg" alt="Python versions"></a>
  <a href="https://github.com/alirezatheh/auto-bump-versions/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License: MIT"></a>
  <a href="https://keepachangelog.com/en/1.1.0/"><img src="https://img.shields.io/badge/changelog-Keep%20a%20Changelog-orange.svg" alt="Keep a Changelog"></a>
</p>

---

## Highlights
- **Automatic SemVer inference:** Infers major, minor, or patch bumps directly from Keep a Changelog (`[Unreleased]`) subsections (`Changed`, `Removed`, `Added`, `Deprecated`, `Fixed`, `Security`), or honors an explicit `new-version` target.
- **GitHub Release parity checks:** Verifies that the latest released version in `CHANGELOG.md` matches the latest GitHub Release tag before modifying files, preventing duplicate or out-of-order bumps.
- **Optional BumpVer synchronization:** Updates version strings across `pyproject.toml`, `__init__.py`, and any other configured BumpVer targets in one commit.
- **Hardened GitHub Action:** Installs into an isolated `${RUNNER_TEMP}` virtual environment, passes all tokens and inputs through step `env:` blocks instead of shell interpolation, and writes directly to `GITHUB_OUTPUT`.
- **Clean Architecture & CQRS CLI:** Usable both as a composite GitHub Action (`alirezatheh/auto-bump-versions@v2`) and as a standalone Typer CLI (`auto-bump-versions validate`, `auto-bump-versions bump`).

---

## GitHub Action Usage
```yaml
name: Bump Version

on:
  workflow_dispatch:
    inputs:
      new-version:
        description: "Optional explicit semantic version (for example 1.3.0)"
        required: false

permissions:
  contents: write

jobs:
  bump-versions:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.14"
      - id: bump
        uses: alirezatheh/auto-bump-versions@v2
        with:
          github-token: ${{ secrets.GITHUB_TOKEN }}
          new-version: ${{ inputs.new-version }}
          use-bumpver: "true"
      - run: echo "Bumped to ${{ steps.bump.outputs.new-version }}"
```

### Inputs
| Input            | Required | Default                       | Description                                                                                            |
|------------------|----------|-------------------------------|--------------------------------------------------------------------------------------------------------|
| `github-token`   | Yes      | —                             | GitHub token with permission to read releases and push commits.                                        |
| `new-version`    | No       | `""`                          | Explicit SemVer target (for example `1.2.3`). When omitted, inferred from `[Unreleased]` subsections.  |
| `use-bumpver`    | No       | `"false"`                     | Synchronize version strings in additional files using BumpVer (`bumpver.toml` or `[tool.bumpver]`).    |
| `changelog-path` | No       | `"CHANGELOG.md"`              | Path to the Keep a Changelog file relative to the repository root.                                     |
| `dry-run`        | No       | `"false"`                     | Validate and compute the next version without modifying files or committing/pushing changes.           |
| `commit-message` | No       | `"Bump version to {version}"` | Commit message template for the release bump commit (`{version}` is replaced with the bumped version). |

### Outputs
| Output        | Description                                                            |
|---------------|------------------------------------------------------------------------|
| `new-version` | Canonical `MAJOR.MINOR.PATCH` version bumped (or computed in dry-run). |

---

## SemVer Inference Rules
When `new-version` is omitted, the next version is inferred from non-empty Keep a Changelog subsections under `## [Unreleased]`:

| Current Version | `Changed` / `Removed` | `Added` / `Deprecated` | `Fixed` / `Security` |
|-----------------|-----------------------|------------------------|----------------------|
| None (`0.0.0`)  | Minor (`0.1.0`)       | Minor (`0.1.0`)        | Patch (`0.0.1`)      |
| `0.y.z`         | Minor (`0.(y+1).0`)   | Minor (`0.(y+1).0`)    | Patch (`0.y.(z+1)`)  |
| `>= 1.0.0`      | Major (`(x+1).0.0`)   | Minor (`x.(y+1).0`)    | Patch (`x.y.(z+1)`)  |

---

## Local CLI Usage
```bash
pip install git+https://github.com/alirezatheh/auto-bump-versions.git

# Validate local CHANGELOG.md against GitHub Releases
auto-bump-versions validate --repository owner/repo --token "$GITHUB_TOKEN"

# Dry-run bump to inspect the inferred next version
auto-bump-versions bump --dry-run

# Bump CHANGELOG.md and synchronize BumpVer targets
auto-bump-versions bump --use-bumpver
```

---

## Development
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/pre-commit install --hook-type pre-commit --hook-type commit-msg
.venv/bin/pre-commit run --all-files
.venv/bin/mypy src/auto_bump_versions
.venv/bin/pytest --cov --cov-report=term-missing --cov-fail-under=100 --enforce-test-budget
```

See [docs/architecture.md](docs/architecture.md), [docs/testing.md](docs/testing.md), and [CONTRIBUTING.md](CONTRIBUTING.md) for engineering standards.

---

## Acknowledgements
Originally inspired by [etils-actions/pypi-auto-publish](https://github.com/etils-actions/pypi-auto-publish) and [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
