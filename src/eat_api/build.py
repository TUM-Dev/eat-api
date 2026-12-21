# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, Optional, Protocol, Tuple

import deepl

from eat_api.entities import Canteen, Label, Language, Week
from eat_api.openmensa import write_openmensa_feed
from eat_api.parsers import MenuParser
from eat_api.translate import Translator, translate_weeks

JSON_VERSION: str = "3.0"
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
    weeks: Dict[Tuple[int, int], Week],
    directory: Path,
    canteen: Canteen,
    *,
    combine: bool = True,
) -> Dict[str, Any]:
    for (year, calendar_week), week in weeks.items():
        week_json = week.to_json_obj()
        week_json["version"] = JSON_VERSION
        dump_json(directory / str(year) / f"{calendar_week:02}.json", week_json)

    combined_payload: Dict[str, Any] = {
        "version": JSON_VERSION,
        "canteen_id": canteen.canteen_id,
        "weeks": [week.to_json_obj() for week in weeks.values()],
    }
    if combine:
        dump_json(directory / "combined.json", combined_payload)
    return combined_payload


def write_enums(directory: Path) -> None:
    enums_dir = directory / "enums"
    enum_files: dict[str, Sequence[JsonSerializable]] = {
        "canteens.json": list(Canteen),
        "labels.json": list(Label),
        "languages.json": list(Language),
    }
    for filename, items in enum_files.items():
        dump_json(enums_dir / filename, [item.to_json_obj() for item in items])


def _fetch_canteen(canteen: Canteen) -> Tuple[Canteen, Optional[Dict[Tuple[int, int], Week]]]:
    parser = MenuParser.for_canteen(canteen)
    if parser is None:
        logger.warning("No parser registered for %s", canteen.canteen_id)
        return canteen, None
    menus = parser.parse(canteen)
    if not menus:
        logger.warning("Skipping unavailable menu for %s", canteen.canteen_id)
        return canteen, None
    return canteen, Week.to_weeks(menus)


def _collect_translatable_texts(canteen_weeks: Dict[Canteen, Dict[Tuple[int, int], Week]]) -> set[str]:
    texts: set[str] = set()
    for weeks in canteen_weeks.values():
        for week in weeks.values():
            for menu in week.days:
                for dish in menu.dishes:
                    if dish.name:
                        texts.add(dish.name)
                    if dish.dish_type:
                        texts.add(dish.dish_type)
    return texts


def build_all(
    destination: Path,
    *,
    cache_file: Optional[Path] = None,
    translate: bool = True,
    max_workers: int = 8,
) -> None:
    """Fetch all canteens concurrently, translate, and atomically copy fresh outputs into destination."""
    canteen_weeks: Dict[Canteen, Dict[Tuple[int, int], Week]] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for canteen, weeks in executor.map(_fetch_canteen, list(Canteen)):
            if weeks:
                canteen_weeks[canteen] = weeks

    if not canteen_weeks:
        raise RuntimeError("No menus available. Refusing to publish an empty build.")

    with tempfile.TemporaryDirectory() as tmp_name:
        staging = Path(tmp_name)

        # 1. Write German menus (de/)
        de_dir = staging / "de"
        de_combined = [
            write_canteen_json(weeks, de_dir / canteen.canteen_id, canteen, combine=True)
            for canteen, weeks in sorted(canteen_weeks.items(), key=lambda item: item[0].canteen_id)
        ]
        dump_json(de_dir / "all.json", {"canteens": de_combined})

        # 2. Translate in-memory once and write English menus (en/)
        if translate:
            en_dir = staging / "en"
            en_cache = en_dir / "translations.json"
            if cache_file is not None and cache_file.is_file():
                en_cache.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(cache_file, en_cache)

            translator = Translator(os.getenv("DEEPL_API_KEY"), en_cache, source="DE", target="EN-US")
            if en_cache.is_file():
                translator.load_cache()

            active_texts = _collect_translatable_texts(canteen_weeks)
            try:
                translator.prefetch(active_texts)
                en_combined = []
                for canteen, weeks in sorted(canteen_weeks.items(), key=lambda item: item[0].canteen_id):
                    translated = translate_weeks(weeks, translator)
                    en_combined.append(
                        write_canteen_json(translated, en_dir / canteen.canteen_id, canteen, combine=True),
                    )
                dump_json(en_dir / "all.json", {"canteens": en_combined})
                translator.prune_cache(active_texts)
            except (deepl.exceptions.DeepLException, ValueError) as exc:
                logger.error("Skipping English translation: %s", exc)
            finally:
                if translator.cache:
                    translator.save_cache()

        # 3. Generate OpenMensa feeds from already-parsed menus (no duplicate fetch)
        for canteen in OPENMENSA_CANTEENS:
            if canteen in canteen_weeks:
                write_openmensa_feed(canteen_weeks[canteen], staging / canteen.canteen_id)

        # 4. Write enum metadata
        write_enums(staging)

        # 5. Copy staged files into destination without wiping previously published menus
        destination.mkdir(parents=True, exist_ok=True)
        shutil.copytree(staging, destination, dirs_exist_ok=True)
