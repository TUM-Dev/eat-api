# AGENTS.md

Guidance for coding agents working in `TUM-Dev/eat-api`.

## Project Overview

`eat-api` scrapes daily/weekly menus for student canteens around TUM (Munich, Garching, Weihenstephan, Straubing, Heilbronn), publishes them as a static JSON API (v3.0) and OpenMensa XML feeds, translates menus to English via DeepL, and deploys the result to the `gh-pages` branch.

There are **two distinct branches**:
- `master`: Python scraper, CLI, translation script, tests, OpenAPI spec (`openapi.yml`), and GitHub Actions workflows.
- `gh-pages`: Published static JSON/XML feeds **plus** the lightweight Mithril + Bulma + i18next web frontend (`index.html`, `js/`, `css/`), with its own `.pre-commit-config.yaml` and `.github/workflows/ci-website.yml`.

## Repository Layout

- `src/eat_api/entities.py` — Domain models (`Canteen`, `CanteenInfo`, `Location`, `OpenHours`, `Price`, `Prices`, `Label`, `Language`, `Dish`, `Menu`, `Week`).
- `src/eat_api/parsers/` — Parser package (`MenuParser` base with automatic registration, `StudentenwerkMenuParser`, `FMIBistroMenuParser`, `MedizinerMensaMenuParser`, `StraubingMensaMenuParser`, `MensaBildungscampusHeilbronnParser`).
- `src/eat_api/build.py` — Full publish pipeline (concurrent fetching, `de/` & `en/` JSON output, OpenMensa XML, `enums/*.json`, `JSON_VERSION = "3.0"`).
- `src/eat_api/main.py` — CLI entry point (`eat-api`).
- `src/eat_api/cli.py` — CLI argument parser.
- `src/eat_api/translate.py` — DeepL batch translation (`DE` → `EN-US`) with pruned JSON cache (`en/translations.json`).
- `src/eat_api/openmensa.py` — OpenMensa XML feed generator (used for `fmi-bistro`).
- `tests/` — `pytest` suite with `syrupy` JSON snapshots (`tests/__snapshots__/`).
- `openapi.yml` — OpenAPI specification (deployed to Swagger docs via `.github/workflows/swagger.yml`).

## Development Commands

Dependencies are managed with `uv` (`pyproject.toml` + `uv.lock`; keep `uv.lock` in sync whenever dependencies change).

```bash
# Install dependencies (including dev tools)
uv sync --locked --all-extras --dev

# Run tests
uv run --locked pytest

# Update syrupy snapshots (only when output changes intentionally)
uv run --locked pytest --snapshot-update

# Lint & format check (matches pre-commit)
uv run ruff check .
uv run ruff format --check .

# Type check (matches pre-commit)
uv run mypy --check-untyped-defs src/

# Run CLI
uv run eat-api --canteen-ids
uv run eat-api -p mensa-garching
uv run eat-api -p mensa-garching -j ./out -c
uv run eat-api --build ./dist --no-translate
```

System packages required for full parsing/builds on Linux: `poppler-utils` (`/usr/bin/pdftotext` for PDF parsers), `libxml2-dev`, `libxslt1-dev`.

## Conventions & Important Details

- **Maintain v3 API compatibility**: Do not introduce breaking schema changes to published JSON endpoints (`<lang>/<canteen>/<year>/<week>.json`, `<lang>/<canteen>/combined.json`, `<lang>/all.json`, `enums/*.json`).
- **Adding a canteen**:
  1. Add the enum entry to `Canteen` in `src/eat_api/entities.py` (follow existing naming like `MENSA_*`, `STUBISTRO_*`, `STUCAFE_*`; `canteen_id` is auto-derived as lowercase hyphenated enum name).
  2. Register it in the corresponding parser's `canteens` set in `src/eat_api/parsers/`.
  3. Update the canteen table in `README.md`.
  4. Add an HTML/text fixture under `tests/assets/` and a parser test in `tests/test_fetching.py`.
- **ISO calendar weeks**: Menus are grouped by `(iso_year, iso_week)` via `Week.to_weeks()` to avoid year-boundary collisions.
- **Resilient publishing**: `eat-api --build` stages output in a temporary directory and copies into `dist/` so a single failing canteen source skips cleanly without overwriting previously published menus.
- **Code style**: Ruff (`line-length = 120`, LF line endings, rules in `pyproject.toml`), strict mypy settings (`--check-untyped-defs`), and pre-commit hooks (`.pre-commit-config.yaml`).
- **Website changes (`gh-pages`)**: Branch off `origin/gh-pages` and open PRs targeting `gh-pages`. Respect `.eslintrc.js` (4-space indent, double quotes, semicolons, LF) and keep English/German strings in `js/modules/translation.js` in sync.
