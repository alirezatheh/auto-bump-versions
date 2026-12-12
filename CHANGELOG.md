# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.0.0] - 2026-12-12

### Changed
- Rebuilt package with Clean Architecture, CQRS mediator, `inject` DI container, and Typer CLI (`auto-bump-versions`) targeting Python 3.11-3.14.
- Replaced private `keepachangelog` internals with a pure, strictly typed Keep a Changelog domain parser, version guesser, and link updater.
- Hardened `action.yaml` to install into an isolated `${RUNNER_TEMP}` virtual environment and pass all inputs and tokens through step `env:` blocks instead of shell interpolation.

### Fixed
- Fixed `GITHUB_OUTPUT` emission to write directly to the file path specified by `GITHUB_OUTPUT` instead of printing redirection syntax to stdout.
- Fixed version validation failure handling so invalid version progression exits non-zero instead of returning without raising `typer.Exit`.

### Added
- Added `changelog-path`, `dry-run`, and `commit-message` inputs to `action.yaml` and corresponding CLI options.
- Added full unit and integration test suites with 100% line and branch coverage, AST architecture boundary checks, and CI across Python 3.11-3.14.

## [1.0.0] - 2022-11-24

### Added
- Initial GitHub Action release supporting Keep a Changelog bumping and optional BumpVer synchronization.

[unreleased]: https://github.com/alirezatheh/auto-bump-versions/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/alirezatheh/auto-bump-versions/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/alirezatheh/auto-bump-versions/releases/tag/v1.0.0
