# Architecture

`auto-bump-versions` follows Clean Architecture paired with an in-process CQRS mediator and `inject` dependency injection. Dependencies point strictly inward toward `domain/`.

---

## Layers
| Layer            | Path                                     | Responsibility                                                                                                 | Allowed Dependencies                           |
|------------------|------------------------------------------|----------------------------------------------------------------------------------------------------------------|------------------------------------------------|
| Domain           | `src/auto_bump_versions/domain/`         | Pure `SemanticVersion`, changelog models, exceptions, Keep a Changelog parser, SemVer inference, and rewriter. | Python standard library only.                  |
| Application      | `src/auto_bump_versions/application/`    | `Mediator`, CQRS `ValidateVersionsQuery`, `BumpVersionsCommand`, and abstract ports under `interfaces/`.       | `domain/`, `inject`, and own `application/`.   |
| Infrastructure   | `src/auto_bump_versions/infrastructure/` | Concrete adapters: `GitHubReleaseService` (`httpx`), `BumpVerService` (`bumpver`), and `GitHubOutputService`.  | `domain/`, `application/`, external libraries. |
| Composition Root | `src/auto_bump_versions/di.py`           | Wires `DIContainer`, `inject` bindings, and `override_dependencies`.                                           | All inner layers and adapters.                 |
| Presentation     | `src/auto_bump_versions/presentation/`   | Public Python facade (`validate_versions`, `bump_versions`) and Typer CLI (`auto-bump-versions`).              | `domain/`, `application/`, `di.py`, `typer`.   |

---

## Enforcement
AST tests in `tests/units/domain/test_architecture_boundaries.py` verify layer import boundaries, confirm zero `repositories/` or `application/services/` packages exist, confirm every `application/interfaces/` port has a concrete adapter in `infrastructure/services/`, and confirm every CQRS handler is decorated with `@Mediator.register` and registered in `Mediator`.
