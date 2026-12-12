# Contributing to Auto-Bump-Versions

Thank you for contributing to `auto-bump-versions`. All pull requests target `main` and are validated against the repository's Clean Architecture, strict typing, 100% branch coverage, and pre-commit rules.

---

## Development Setup
1. Install Python `3.14` (see `.python-version`; Python `3.11`–`3.14` are supported in CI).
2. Create an isolated virtual environment and install editable development dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/pre-commit install --hook-type pre-commit --hook-type commit-msg
```

---

## Coding Standards
- **Formatting and linting:** Black (`88` chars), isort (`--profile=black`), Flake8 with Google-style docstrings (`<= 79` chars) and PEP 484 type annotations, Bandit, and detect-secrets.
- **Strict typing:** `.venv/bin/mypy src/auto_bump_versions` must pass with `strict = true`.
- **Python file rules:** Enforced by `local/precommit/check_python_file_guidelines.py` and `local/precommit/check_no_inline_comments.py` (no shebangs, no empty `__init__.py`, no `from __future__ import annotations`, Typer for CLI code, `pathlib` over `os.path`, `os.getenv` over `os.environ`, absolute imports under `src/`, built-in generics, `%s` lazy logging, no inline comments except allowed tooling directives).
- **Markdown:** Let editors soft-wrap paragraphs and bullets without hard-wrapping lines.
- **Git workflow:** Work on lowercase kebab-case branches off `main`. Write plain imperative present-tense commit messages without conventional-commit prefixes (`feat:`, `fix:`, etc.) or attribution trailers.

---

## Verification Before Opening a PR
```bash
.venv/bin/pre-commit run --all-files
.venv/bin/mypy src/auto_bump_versions
.venv/bin/pytest --cov --cov-report=term-missing --cov-fail-under=100 --enforce-test-budget
.venv/bin/python local/devtools/diff_coverage.py --base main
```

See [docs/architecture.md](docs/architecture.md) and [docs/testing.md](docs/testing.md) for architecture and test design rules.
