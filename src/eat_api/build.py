import json
import logging
import os
import shutil
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Protocol

import deepl

from eat_api.entities import Canteen, Label, Language, Week
from eat_api.openmensa import write_openmensa_feed
from eat_api.parsers import MenuParser
from eat_api.translate import Translator, collect_texts, translate_weeks

JSON_VERSION: str = "3.0"
"""
The current version of the JSON output.
Should be incremented as soon as the JSON output format changed in any way, shape or form.
"""

OPENMENSA_CANTEENS = {Canteen.FMI_BISTRO}

logger = logging.getLogger(__name__)


class JsonSerializable(Protocol):
    def to_json_obj(self) -> dict[str, object]: ...


def dump_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as outfile:
        json.dump(payload, outfile, separators=(",", ":"), ensure_ascii=False)


def enum_to_json(items: Sequence[JsonSerializable]) -> str:
    return json.dumps([item.to_json_obj() for item in items], separators=(",", ":"), ensure_ascii=False)


def write_canteen_json(
    weeks: dict[tuple[int, int], Week],
    directory: Path,
    canteen: Canteen,
    *,
    combine: bool = True,
) -> dict[str, Any]:
    for (year, calendar_week), week in weeks.items():
        # write JSON to file: <year>/<calendar_week>.json
        week_json = week.to_json_obj()
        week_json["version"] = JSON_VERSION
        dump_json(directory / str(year) / f"{calendar_week:02}.json", week_json)

    # write all weeks to one JSON object
    combined_payload: dict[str, Any] = {
        "version": JSON_VERSION,
        "canteen_id": canteen.canteen_id,
        "weeks": [week.to_json_obj() for week in weeks.values()],
    }
    if combine:
        dump_json(directory / "combined.json", combined_payload)
    return combined_payload


def write_enums(directory: Path) -> None:
    enum_files: dict[str, Sequence[JsonSerializable]] = {
        "canteens.json": list(Canteen),
        "labels.json": list(Label),
        "languages.json": list(Language),
    }
    for filename, items in enum_files.items():
        dump_json(directory / "enums" / filename, [item.to_json_obj() for item in items])


def _fetch_canteen(canteen: Canteen) -> tuple[Canteen, dict[tuple[int, int], Week] | None]:
    parser = MenuParser.for_canteen(canteen)
    if parser is None:
        logger.warning("No parser registered for %s", canteen.canteen_id)
        return canteen, None
    menus = parser.parse(canteen)
    if not menus:
        logger.warning("Skipping unavailable menu for %s", canteen.canteen_id)
        return canteen, None
    return canteen, Week.to_weeks(menus)


def _write_language_menus(
    canteen_weeks: dict[Canteen, dict[tuple[int, int], Week]],
    directory: Path,
) -> None:
    # Combine all combined.json files to one all.json file
    combined = [
        write_canteen_json(weeks, directory / canteen.canteen_id, canteen, combine=True)
        for canteen, weeks in canteen_weeks.items()
    ]
    dump_json(directory / "all.json", {"canteens": combined})


def _translate_and_write(
    canteen_weeks: dict[Canteen, dict[tuple[int, int], Week]],
    en_dir: Path,
    cache_file: Path | None,
) -> None:
    en_cache = en_dir / "translations.json"
    # keep translations cache
    if cache_file is not None and cache_file.is_file():
        en_cache.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cache_file, en_cache)

    translator = Translator(os.getenv("DEEPL_API_KEY"), en_cache, source="DE", target="EN-US")
    if en_cache.is_file():
        translator.load_cache()

    active_texts = collect_texts(week for weeks in canteen_weeks.values() for week in weeks.values())
    try:
        translator.prefetch(active_texts)
        translated = {canteen: translate_weeks(weeks, translator) for canteen, weeks in canteen_weeks.items()}
        _write_language_menus(translated, en_dir)
        translator.prune_cache(active_texts)
    except (deepl.exceptions.DeepLException, ValueError) as exc:
        logger.error("Skipping English translation: %s", exc)
    finally:
        # always update cache to prevent future rate-limits
        if translator.cache:
            translator.save_cache()


def build_all(
    destination: Path,
    *,
    cache_file: Path | None = None,
    translate: bool = True,
    max_workers: int = 8,
) -> None:
    """Fetch all canteens concurrently, translate, and copy fresh outputs into destination."""
    # single failing canteen should not impact others
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        fetched = executor.map(_fetch_canteen, Canteen)
        canteen_weeks = dict(
            sorted(
                ((canteen, weeks) for canteen, weeks in fetched if weeks),
                key=lambda item: item[0].canteen_id,
            )
        )

    if not canteen_weeks:
        raise RuntimeError("No menus available. Refusing to publish an empty build.")

    # Only combine fresh menus. Leave previous files intact when a fetch fails.
    with tempfile.TemporaryDirectory() as tmp_name:
        staging = Path(tmp_name)

        _write_language_menus(canteen_weeks, staging / "de")
        if translate:
            _translate_and_write(canteen_weeks, staging / "en", cache_file)

        for canteen in OPENMENSA_CANTEENS & canteen_weeks.keys():
            write_openmensa_feed(canteen_weeks[canteen], staging / canteen.canteen_id)

        write_enums(staging)

        destination.mkdir(parents=True, exist_ok=True)
        shutil.copytree(staging, destination, dirs_exist_ok=True)
