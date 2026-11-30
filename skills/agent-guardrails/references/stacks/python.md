# Python

## Layer map
| Layer | Tools |
|---|---|
| L1 types/architecture | mypy `--strict` or pyright strict; Pydantic models at I/O boundaries; `Protocol`s; `NewType` |
| L2 static | Ruff (`TID` banned-api, `TID252` relative imports, `ANN`, `S`, `BLE`, `PL`), import-linter (layers/forbidden contracts), `vulture` (dead code), custom flake8/pylint checkers or `ast`-based scripts |
| L3 verification | pytest, Hypothesis (property), `pytest-asyncio`, Playwright for web UIs, mutation testing (`mutmut`) |
| Enforcement | pre-commit + CI: `ruff check && ruff format --check && mypy && pytest` |

## Banning APIs
Ruff `[tool.ruff.lint.flake8-tidy-imports.banned-api]` with `msg` text (see
`assets/examples/python.pyproject-guardrails.toml`). For patterns Ruff cannot express, write a
small `ast`-walker check and run it in pre-commit.

## Boundaries
import-linter contracts: `layers` (api > services > domain) and `forbidden` (domain must not import infra).

## Frameworks
- **Django:** forbid raw SQL outside the repository module; ban `objects.all()` in views without pagination via custom check.
- **FastAPI:** response models required; ban sync I/O in `async def` (`ASYNC` Ruff rules).
- **SQLAlchemy:** one session factory module; ban `session` imports in domain layer.

## Gotchas
Untyped legacy code: adopt mypy per-module (`[[tool.mypy.overrides]]`) and ratchet the list down.
