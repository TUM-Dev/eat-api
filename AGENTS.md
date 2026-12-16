# AGENTS.md

Guidance for coding agents working in `TUM-Dev/eat-api`.

## Project Overview

`eat-api` scrapes daily/weekly menus for student canteens around TUM (Munich, Garching, Weihenstephan, Straubing, Heilbronn), publishes them as a static JSON API (v2.1) and OpenMensa XML feeds, translates menus to English via DeepL, and deploys the result to the `gh-pages` branch.

There are **two distinct branches**:
- `master`: Python scraper, CLI, translation script, tests, OpenAPI spec (`openapi.yml`), and GitHub Actions workflows.
- `gh-pages`: Published static JSON/XML feeds **plus** the lightweight Mithril + Bulma + i18next web frontend (`index.html`, `js/`, `css/`), with its own `.pre-commit-config.yaml` and `.github/workflows/ci-website.yml`.

## Repository Layout

- `src/entities.py` — Domain models (`Canteen`, `Location`, `OpenHours`, `Price`, `Prices`, `Label`, `Language`, `Dish`, `Menu`, `Week`).
- `src/menu_parser.py` — Parser implementations (`StudentenwerkMenuParser`, `FMIBistroMenuParser`, `MedizinerMensaMenuParser`, `StraubingMensaMenuParser`, `MensaBildungscampusHeilbronnParser`).
- `src/main.py` — CLI entry point, parser dispatch, JSON serialization (`JSON_VERSION = "2.1"`).
- `src/cli.py` — CLI argument parser.
- `src/translate.py` — DeepL batch translation (`DE` → `EN-US`) with JSON cache (`en/translations.json`).
- `src/openmensa.py` — OpenMensa XML feed generator (used for `fmi-bistro`).
- `src/enum_json_creator.py` — Exports `enums/canteens.json`, `enums/labels.json`, `enums/languages.json`.
- `scripts/parse.sh` — Full publish pipeline (parallel canteen parsing, `combine.py`, `translate.py`, `reformat.py`, OpenMensa, enum JSONs).
- `scripts/combine.py` / `scripts/reformat.py` — Generates `all.json` and deprecated German-only `all_ref.json`.
- `src/test/` — `pytest` suite with `syrupy` JSON snapshots (`src/test/__snapshots__/`).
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

# Run CLI for a single canteen
uv run src/main.py --canteen-ids
uv run src/main.py -p mensa-garching
uv run src/main.py -p mensa-garching -j ./out -c
```

System packages required for full parsing/builds on Linux: `poppler-utils` (`/usr/bin/pdftotext` for PDF parsers), `libxml2-dev`, `libxslt1-dev`.

## Conventions & Important Details

- **Maintain v2 API compatibility**: Do not introduce breaking schema changes to published JSON endpoints (`<canteen>/<year>/<week>.json`, `<canteen>/combined/combined.json`, `all.json`, `canteens.json`, `enums/*.json`). `all_ref.json` is deprecated and intentionally German-only.
- **Adding a canteen**:
  1. Add the enum entry to `Canteen` in `src/entities.py` (follow existing naming like `MENSA_*`, `STUBISTRO_*`, `STUCAFE_*`; `canteen_id` is auto-derived as lowercase hyphenated enum name).
  2. Register it in the corresponding `MenuParser.canteens` set in `src/menu_parser.py`.
  3. Update the canteen table in `README.md`.
  4. Add an HTML/text fixture under `src/test/assets/` and a parser test in `src/test/test_fetching.py`.
- **ISO calendar weeks**: Menus are grouped by `(iso_year, iso_week)` via `Week.to_weeks()` to avoid year-boundary collisions.
- **Resilient publishing**: `scripts/parse.sh` writes into a temporary directory and copies into `dist/` so a single failing canteen source skips cleanly without overwriting previously published menus.
- **Code style**: Ruff (`line-length = 120`, LF line endings, rules in `pyproject.toml`), strict mypy settings (`--check-untyped-defs`), and pre-commit hooks (`.pre-commit-config.yaml`).
- **Website changes (`gh-pages`)**: Branch off `origin/gh-pages` and open PRs targeting `gh-pages`. Respect `.eslintrc.js` (4-space indent, double quotes, semicolons, LF) and keep English/German strings in `js/modules/translation.js` in sync.
