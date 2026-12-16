# 🍽️ eat-api

[![CI](https://github.com/TUM-Dev/eat-api/actions/workflows/ci.yml/badge.svg)](https://github.com/TUM-Dev/eat-api/actions/workflows/ci.yml)
[![Publish](https://github.com/TUM-Dev/eat-api/actions/workflows/publish.yml/badge.svg)](https://github.com/TUM-Dev/eat-api/actions/workflows/publish.yml)

Simple static JSON API for the canteens of the [Studierendenwerk München Oberbayern](https://www.studierendenwerk-muenchen-oberbayern.de/) and other student food places around TUM 🎓🥗

> ✨ **Just hungry?** Check out **[menu.tum.sexy](https://menu.tum.sexy)** for a full-featured web frontend, browse the lightweight viewer at **[eat-api.tum.sexy](https://eat-api.tum.sexy/)**, or explore the **[OpenAPI / Swagger Docs](https://tum-dev.github.io/eat-api/docs/)**.

## 🏫 Supported Canteens

| Name                           | API-key                        | Address                                                                                                                     |
|:-------------------------------|:-------------------------------|:----------------------------------------------------------------------------------------------------------------------------|
| Mensa Arcisstraße              | `mensa-arcisstr`               | [Arcisstraße 17, München](https://www.google.com/maps?q=Arcisstraße+17,+München)                                            |
| Mensa Garching                 | `mensa-garching`               | [Boltzmannstraße 19, Garching](https://www.google.com/maps?q=Boltzmannstraße+19,+Garching)                                  |
| Mensa Leopoldstraße            | `mensa-leopoldstr`             | [Leopoldstraße 13a, München](https://www.google.com/maps?q=Leopoldstraße+13a,+München)                                      |
| Mensa Lothstraße               | `mensa-lothstr`                | [Lothstraße 13d, München](https://www.google.com/maps?q=Lothstraße+13d,+München)                                            |
| Mensa Martinsried              | `mensa-martinsried`            | [Großhaderner Straße 6, Planegg-Martinsried](https://www.google.com/maps?q=Großhaderner%20Straße+6,+Planegg-Martinsried)    |
| Mensa Pasing                   | `mensa-pasing`                 | [Am Stadtpark 20, München](https://www.google.com/maps?q=Am%20Stadtpark+20,+München)                                        |
| Mensa Ottobrunn-Taufkirchen    | `mensa-ottobrunn`              | [Willy-Messerschmitt-Straße 5, Taufkirchen](https://www.google.com/maps?q=Willy-Messerschmitt-Straße+5,+Taufkirchen)        |
| Mensa Weihenstephan            | `mensa-weihenstephan`          | [Maximus-von-Imhof-Forum 5, Freising](https://www.google.com/maps?q=Maximus-von-Imhof-Forum+5,+Freising)                    |
| StuBistro Arcisstraße          | `stubistro-arcisstr`           | [Arcisstraße 12, München](https://www.google.com/maps?q=Arcisstraße+12,+München)                                            |
| StuBistro Goethestraße         | `stubistro-goethestr`          | [Goethestraße 70, München](https://www.google.com/maps?q=Goethestraße+70,+München)                                          |
| StuBistro Butenandstr          | `stubistro-butenandstr`        | [Butenandtstraße 13, Gebäude F, München](https://www.google.com/maps?q=Butenandtstraße+13,+Gebäude+F,+München)              |
| StuBistro Rosenheim            | `stubistro-rosenheim`          | [Hochschulstraße 1, Rosenheim](https://www.google.com/maps?q=Hochschulstraße+1,+Rosenheim)                                  |
| StuBistro Schellingstraße      | `stubistro-schellingstr`       | [Schellingstraße 3, München](https://www.google.com/maps?q=Schellingstraße+3,+München)                                      |
| StuBistro Martinsried          | `stubistro-martinsried`        | [Großhadernerstr. 9a, 82152 Planegg-Martinsried](https://www.google.com/maps/place/Gro%C3%9Fhaderner+Str.+9,+82152+Planegg) |
| StuCafé Adalbertstraße         | `stucafe-adalbertstr`          | [Adalbertstraße 5, München](https://www.google.com/maps?q=Adalbertstraße+5,+München)                                        |
| StuCafé Akademie Weihenstephan | `stucafe-akademie-weihenstephan` | [Alte Akademie 1, Freising](https://www.google.com/maps?q=Alte%20Akademie+1,+Freising)                                    |
| StuCafé Arcisstraße (Audimax)  | `stucafe-arcisstr`             | [Arcisstraße 21, 80333 München](https://www.google.com/maps?q=Arcisstraße+21,+80333+München)                                |
| StuCafé Weihenstephan-Maximus  | `stucafe-weihenstephan-maximus` | [Maximus-von-Imhof-Forum 5, 85354 Freising](https://www.google.com/maps/place/Maximus-von-Imhof-Forum+5,+85354+Freising)   |
| StuCafé Boltzmannstraße        | `stucafe-boltzmannstr`         | [Boltzmannstraße 15, Garching](https://www.google.com/maps?q=Boltzmannstraße+15,+Garching)                                  |
| StuCafé in der Mensa Garching  | `stucafe-garching`             | [Boltzmannstraße 19, Garching](https://www.google.com/maps?q=Boltzmannstraße+19,+Garching)                                  |
| StuCafé Karlstraße             | `stucafe-karlstr`              | [Karlstraße 6, München](https://www.google.com/maps?q=Karlstraße+6,+München)                                                |
| StuCafé Pasing                 | `stucafe-pasing`               | [Am Stadtpark 20, München](https://www.google.com/maps?q=Am%20Stadtpark+20,+München)                                        |
| FMI Bistro Garching            | `fmi-bistro`                   | [Boltzmannstraße 3, Garching](https://www.google.com/maps?q=Boltzmannstraße+3,+Garching)                                    |
| Mensa Bildungscampus Heilbronn | `mensa-bildungscampus-heilbronn` | [Bildungscampus 8, Heilbronn](https://maps.app.goo.gl/Jq2p9fKkjTMPrvd39)                                                  |

### 🔗 Menu Sources

The Studierendenwerk parser uses the [current menu pages](https://www.studierendenwerk-muenchen-oberbayern.de/gastronomie/speiseplan/index-de.html).
Adalbertstraße, Weihenstephan Akademie, and Weihenstephan Maximus use source IDs `452`, `456`, and `454`;
their existing API keys remain unchanged. Ottobrunn-Taufkirchen uses source ID `433` and API key `mensa-ottobrunn`.
Martinsried (`412`) and Pasing (`432`) publish menus at their existing source IDs.

The [LMU backend](https://github.com/lmu-devs/lmu_app_backend/tree/staging/data_fetcher/src/food) uses the same
Studierendenwerk HTML source and a related parser. Its updated Adalbertstraße and Akademie IDs were useful references;
the IDs above were checked against the provider on 2026-11-04. Our parser reads each dish's attributes together
and scopes queries to each day, avoiding dropped dishes or shifted allergen labels when attributes are missing.

For FMI Bistro, published weekly PDF links on the [operator's website](https://www.wilhelm-gastronomie.de/Uni-Gastronomie/)
take precedence over the legacy PDF URL pattern. As of 2026-11-04, the operator links no weekly PDF and the legacy
URLs return HTTP 404; OpenMensa canteen 773 also lists no available days. Fetching reports unavailable weeks explicitly.
Current FMI menus depend on the operator publishing a usable source again.

## 🏷️ Labels & Allergens

See the full label list (previously _ingredients_) in [`enums/labels.json`](https://tum-dev.github.io/eat-api/enums/labels.json).

## 🚀 Usage

### 🌐 Static JSON API

GitHub Actions publishes static JSON files to the `gh-pages` branch. Each build includes only successfully retrieved menus in `all.json`. If a canteen is unavailable, its previously published files remain accessible—so check the menu dates. If no menus were retrieved, publication stops.

Full endpoint documentation is available at **[tum-dev.github.io/eat-api/docs](https://tum-dev.github.io/eat-api/docs/)**.

Use the ISO week year and two-digit ISO week number in the menu URL (for example, December 30, 2024 falls in week `01` of `2025`):

```text
https://tum-dev.github.io/eat-api/<canteen>/<year>/<week-number>.json
```

For English-translated menus, prefix the path with `en/`:

```text
https://tum-dev.github.io/eat-api/en/<canteen>/<year>/<week-number>.json
```

#### Example

Menu of Mensa Garching for week 20 in 2019:

```text
https://tum-dev.github.io/eat-api/mensa-garching/2019/20.json
```

### 💻 CLI

The JSON files are produced by the CLI in this repository, which you can also run directly:

```bash
$ uv run src/main.py --help
usage: main.py [-h] (-p CANTEEN | --canteen-ids | --print-canteens)
               [-j PATH | --openmensa PATH | -d DATE] [-c]

options:
  -h, --help           show this help message and exit
  -p, --parse CANTEEN  the canteen you want to eat at
  --canteen-ids        prints all available canteen IDs to stdout with a new
                       line after each canteen
  --print-canteens     prints all available canteens formated as JSON
  -j, --jsonify PATH   directory for JSON output
  --openmensa PATH     directory for OpenMensa XML output
  -d, --date DATE      date (DD.MM.YYYY) of the day of which you want to get
                       the menu
  -c, --combine        only for jsonify: creates a "combined.json" file
                       containing all dishes for the canteen specified
```

Pass `-p <canteen>` (e.g. `mensa-garching`) to fetch menus. Omit `-d` to print the whole current week, or use `-j` to emit the JSON files used by the API.

#### Examples

```bash
# Get the menus for the whole current week at Mensa Garching
uv run src/main.py -p mensa-garching

# Get the menu for April 2 at Mensa Arcisstraße
uv run src/main.py -p mensa-arcisstr -d 02.04.2025
```

### 🌍 Translations

Dish names are provided in German by the Studentenwerk and translated via the DeepL API.
Set `DEEPL_API_KEY`, generate JSON files with the CLI, and run the translation script:

```bash
DEEPL_API_KEY="your_key" uv run src/translate.py path/to/json/files output EN-US
```

The third argument selects any DeepL target language (e.g. `EN-US`). Translations are cached in `translations.json` (pass `--no-cache` to disable caching).

### 📦 Generating Enum JSONs

`canteens.json`, `labels.json`, and `languages.json` are generated from the `Canteen`, `Label`, and `Language` enums:

```bash
uv run src/enum_json_creator.py [path/to/directory]
```

If no path is specified, files are written to `./dist/enums`.

## 🌟 Projects Using `eat-api`

- 🍴 **[menu.tum.sexy](https://menu.tum.sexy)** — Full-featured web frontend for TUM canteens
- 📱 **TUM-Campus-App** ([GitHub](https://github.com/TUM-Dev/campus_flutter))
- 🍱 **[Mensaplan](https://mensa.gabriels.cloud/)** ([GitHub](https://github.com/Friendly-Banana/mensaplan))
- 🍽️ **OpenMensa** parser ([openmensa.org](https://openmensa.org) / [GitHub](https://github.com/openmensa/openmensa)) — [Wilhelm Gastronomie im FMI Gebäude der TUM Garching](https://openmensa.org/c/773)
- 🐘 **`FMeat.php` SDK** ([GitHub](https://github.com/jpbernius/fmeat.php))
- 💬 **Telegram bot** for [t.me/lunchgfz](https://t.me/lunchgfz) ([GitLab](https://gitlab.com/raabf/lunchgfz-telegram))

## 🤝 Contributing

### 🛠️ Getting Started

1. Fork and clone this repository
2. Install [uv](https://docs.astral.sh/uv/) (Python 3.10+ required)
3. Install system & Python dependencies:

```bash
sudo apt install libxml2-dev libxslt1-dev poppler-utils
uv sync --locked --all-extras --dev
```

### 🧹 Linting & Pre-commit

Code quality is checked via [Ruff](https://docs.astral.sh/ruff/), [mypy](https://mypy-lang.org/), and [`pre-commit`](https://pre-commit.com/):

```bash
uv run pre-commit install
uv run pre-commit run --all-files
```

### 🧪 Running Tests

```bash
# Run the full test suite
uv run --locked pytest

# Run a specific test class
uv run --locked pytest src/test/test_menu_parser.py::TestStudentenwerkMenuParser
```
