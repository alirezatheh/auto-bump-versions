"""AST tests enforcing Clean Architecture boundaries, ports, and CQRS."""

import ast
from pathlib import Path

import auto_bump_versions
from auto_bump_versions.application.mediator import (
    Mediator,
    ensure_handlers_registered,
)

_PACKAGE_ROOT = Path(auto_bump_versions.__file__).resolve().parent
_EXTERNAL_ADAPTER_LIBRARIES = frozenset({"httpx", "typer", "bumpver"})
_DOMAIN_FORBIDDEN_LIBRARIES = _EXTERNAL_ADAPTER_LIBRARIES | frozenset(
    {"inject", "subprocess"}
)
_HANDLER_BASE_NAMES = frozenset({"ICommandHandler", "IQueryHandler"})


def _collect_imports(directory: Path) -> list[tuple[Path, str]]:
    """Collect all imported module names under `directory`."""
    imports: list[tuple[Path, str]] = []
    for path in sorted(directory.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append((path, alias.name))
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append((path, node.module))
    return imports


def _base_name(node: ast.expr) -> str:
    """Extract the unsubscripted class name from an AST base expression."""
    if isinstance(node, ast.Subscript):
        return _base_name(node.value)
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _collect_abc_interfaces(directory: Path) -> set[str]:
    """Collect abstract `ABC` interface names declared under `directory`."""
    interfaces: set[str] = set()
    for path in sorted(directory.glob("*.py")):
        if path.name == "__init__.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                bases = {_base_name(base) for base in node.bases}
                if "ABC" in bases:
                    interfaces.add(node.name)
    return interfaces


def _collect_implemented_bases(directory: Path) -> set[str]:
    """Collect all base class names inherited by classes in `directory`."""
    implemented: set[str] = set()
    for path in sorted(directory.glob("*.py")):
        if path.name == "__init__.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    implemented.add(_base_name(base))
    return implemented


def test_domain_layer_depends_only_on_stdlib() -> None:
    """Verify `domain/` never imports outer layers or external adapters."""
    domain_dir = _PACKAGE_ROOT / "domain"
    forbidden_layers = (
        "auto_bump_versions.application",
        "auto_bump_versions.infrastructure",
        "auto_bump_versions.presentation",
        "auto_bump_versions.di",
    )

    for path, module in _collect_imports(domain_dir):
        top_level = module.split(".")[0]
        assert (
            top_level not in _DOMAIN_FORBIDDEN_LIBRARIES
        ), f"{path.name} imports forbidden external library {module!r}"
        assert not module.startswith(
            forbidden_layers
        ), f"{path.name} violates Clean Architecture by importing {module!r}"


def test_application_layer_depends_only_on_domain_stdlib_and_inject() -> None:
    """Verify `application/` never imports outer layers or adapters."""
    application_dir = _PACKAGE_ROOT / "application"
    forbidden_layers = (
        "auto_bump_versions.infrastructure",
        "auto_bump_versions.presentation",
        "auto_bump_versions.di",
    )

    for path, module in _collect_imports(application_dir):
        top_level = module.split(".")[0]
        assert (
            top_level not in _EXTERNAL_ADAPTER_LIBRARIES
        ), f"{path.name} imports forbidden adapter library {module!r}"
        assert not module.startswith(
            forbidden_layers
        ), f"{path.name} violates Clean Architecture by importing {module!r}"


def test_infrastructure_layer_never_imports_presentation() -> None:
    """Verify `infrastructure/` never depends on `presentation/`."""
    infrastructure_dir = _PACKAGE_ROOT / "infrastructure"

    for path, module in _collect_imports(infrastructure_dir):
        assert not module.startswith(
            "auto_bump_versions.presentation"
        ), f"{path.name} violates Clean Architecture by importing {module!r}"


def test_no_repositories_or_application_services_directories_exist() -> None:
    """Verify no `repositories/` or `application/services/` packages exist."""
    assert not (_PACKAGE_ROOT / "application" / "services").exists()
    assert not (_PACKAGE_ROOT / "application" / "repositories").exists()
    assert not (_PACKAGE_ROOT / "infrastructure" / "repositories").exists()
    repo_dirs = [path for path in _PACKAGE_ROOT.rglob("repositories") if path.is_dir()]
    assert repo_dirs == []


def test_every_application_interface_is_implemented_by_infrastructure_service() -> None:
    """Verify every interface maps to a concrete infrastructure service."""
    interfaces_dir = _PACKAGE_ROOT / "application" / "interfaces"
    services_dir = _PACKAGE_ROOT / "infrastructure" / "services"

    declared = _collect_abc_interfaces(interfaces_dir)
    implemented = _collect_implemented_bases(services_dir)

    assert declared == {
        "IGitHubReleaseGateway",
        "IVersionSyncGateway",
        "IOutputWriter",
    }
    assert declared.issubset(implemented)


def test_every_command_and_query_handler_is_registered_in_mediator() -> None:
    """Verify every CQRS handler is decorated with `@Mediator.register`."""
    handler_dirs = (
        _PACKAGE_ROOT / "application" / "commands",
        _PACKAGE_ROOT / "application" / "queries",
    )
    discovered: set[str] = set()

    for directory in handler_dirs:
        for path in sorted(directory.glob("*.py")):
            if path.name in {"__init__.py", "base.py"}:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    bases = {_base_name(base) for base in node.bases}
                    if bases & _HANDLER_BASE_NAMES:
                        discovered.add(node.name)
                        decorators = [ast.unparse(d) for d in node.decorator_list]
                        assert (
                            "Mediator.register" in decorators
                        ), f"Handler {node.name} missing @Mediator.register"

    ensure_handlers_registered()
    registered_names = {cls.__name__ for cls in Mediator.registered_handlers().values()}

    assert discovered
    assert discovered.issubset(registered_names)


def test_public_exports_are_complete() -> None:
    """Verify top-level exports remain accessible."""
    expected = {
        "__version__",
        "AutoBumpVersionsError",
        "BumpResult",
        "ChangelogError",
        "ChangelogRelease",
        "GitHubReleaseError",
        "ParsedChangelog",
        "SemanticVersion",
        "ValidationResult",
        "VersionSyncError",
        "VersionValidationError",
        "bump_versions",
        "validate_versions",
    }

    assert expected.issubset(set(auto_bump_versions.__all__))
    for symbol in expected:
        assert hasattr(auto_bump_versions, symbol)
