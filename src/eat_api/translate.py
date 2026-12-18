# -*- coding: utf-8 -*-

import argparse
import json
import logging
import os
import pathlib
import sys
from collections.abc import Iterable
from typing import Any, Protocol

import deepl

from eat_api.entities import Dish, Menu, Week
from eat_api.utils.file_util import load_json

logger = logging.getLogger(__name__)


class TranslatorProtocol(Protocol):
    def prefetch(self, texts: Iterable[str]) -> None: ...
    def translate(self, text: str) -> str: ...


class Translator:
    def __init__(
        self,
        api_key: str | None,
        cache_file: pathlib.Path,
        source: str = "DE",
        target: str = "EN-US",
    ) -> None:
        self.api_key = api_key
        self._client: deepl.DeepLClient | None = deepl.DeepLClient(api_key) if api_key else None
        self.source = source
        self.target = target
        self.cache_file = cache_file
        self.cache: dict[str, str] = {}

    def _require_client(self) -> deepl.DeepLClient:
        if self._client is None:
            raise ValueError("DEEPL_API_KEY is required to translate uncached texts")
        return self._client

    def prefetch(self, texts: Iterable[str]) -> None:
        to_translate = sorted({text for text in texts if text and text not in self.cache})
        if not to_translate:
            return

        result = self._require_client().translate_text(to_translate, source_lang=self.source, target_lang=self.target)
        translations = result if isinstance(result, list) else [result]
        for original, translation in zip(to_translate, translations, strict=True):
            self.cache[original] = translation.text

    def translate(self, text: str) -> str:
        if text in self.cache:
            return self.cache[text]

        result = self._require_client().translate_text(text, source_lang=self.source, target_lang=self.target)
        translated_text = result[0].text if isinstance(result, list) else result.text
        self.cache[text] = translated_text
        return translated_text

    def load_cache(self) -> None:
        self.cache = load_json(self.cache_file)

    def prune_cache(self, active_texts: set[str]) -> None:
        self.cache = {key: value for key, value in self.cache.items() if key in active_texts}

    def save_cache(self) -> None:
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.cache_file, "w", encoding="utf-8") as f:
            json.dump(self.cache, f, separators=(",", ":"), ensure_ascii=False, sort_keys=True)


def collect_texts(weeks: Iterable[Week]) -> set[str]:
    return {
        text
        for week in weeks
        for menu in week.days
        for dish in menu.dishes
        for text in (dish.name, dish.dish_type)
        if text
    }


def translate_weeks(
    weeks: dict[tuple[int, int], Week],
    translator: TranslatorProtocol,
) -> dict[tuple[int, int], Week]:
    # batch translation to reduce API calls
    translator.prefetch(collect_texts(weeks.values()))
    return {
        key: Week(
            week.calendar_week,
            week.year,
            [
                Menu(
                    menu.menu_date,
                    [
                        Dish(
                            translator.translate(dish.name) if dish.name else dish.name,
                            dish.prices,
                            dish.labels,
                            translator.translate(dish.dish_type) if dish.dish_type else dish.dish_type,
                        )
                        for dish in menu.dishes
                    ],
                )
                for menu in week.days
            ],
        )
        for key, week in weeks.items()
    }


def parse_args() -> tuple[argparse.Namespace, pathlib.Path, pathlib.Path]:
    parser = argparse.ArgumentParser(
        description="Translates dishes, requires a DeepL API-Key in the environment variable DEEPL_API_KEY"
    )
    parser.add_argument(
        "input",
        help="input directory",
    )
    parser.add_argument(
        "output",
        help="directory for translated output",
    )
    parser.add_argument("language", help="The language to translate the dishes to")
    parser.add_argument("--source_language", default="DE", help="language the dishes are in")
    parser.add_argument("--no-cache", action="store_true", help="Do not write a cache file")

    args = parser.parse_args()
    input_dir = pathlib.Path(args.input)
    if not input_dir.is_dir():
        sys.exit(f"Input {input_dir} does not exist or is not a directory")

    output_dir = pathlib.Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    return args, input_dir, output_dir


def main() -> None:
    args, input_dir, output_dir = parse_args()

    deepl_api_key = os.getenv("DEEPL_API_KEY")
    cache_file = output_dir / "translations.json"
    translator = Translator(deepl_api_key, cache_file, args.source_language, args.language)
    if cache_file.is_file():
        translator.load_cache()
    elif not args.no_cache:
        logger.info("No cache file %s found", cache_file)

    try:
        for json_file in input_dir.rglob("*.json"):
            # prevent unlimited recursion
            if output_dir in json_file.parents:
                continue
            relative_path = json_file.relative_to(input_dir)
            output_path = output_dir / relative_path
            output_path.parent.mkdir(parents=True, exist_ok=True)
            translate_file(json_file, output_path, translator)
    # always update cache to prevent future rate-limits
    except deepl.exceptions.DeepLException as e:
        logger.error("Error during translation: %s", e)

    if not args.no_cache:
        translator.save_cache()


def translate_file(input_path: pathlib.Path, output_path: pathlib.Path, translator: TranslatorProtocol) -> None:
    logger.info("Translating %s", input_path)
    data = load_json(input_path)

    match input_path.name:
        case "all.json":
            for canteen in data["canteens"]:
                for week in canteen["weeks"]:
                    translate_days(week, translator)
        case "combined.json":
            for week in data["weeks"]:
                translate_days(week, translator)
        case _:
            translate_days(data, translator)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False)


def translate_days(data: dict[str, Any], translator: TranslatorProtocol) -> None:
    # batch translation to reduce API calls
    texts = {
        dish[field]
        for day in data["days"]
        for dish in day["dishes"]
        for field in ("name", "dish_type")
        if dish.get(field)
    }
    translator.prefetch(texts)
    for day in data["days"]:
        for dish in day["dishes"]:
            if dish.get("name"):
                dish["name"] = translator.translate(dish["name"])
            if dish.get("dish_type"):
                dish["dish_type"] = translator.translate(dish["dish_type"])


if __name__ == "__main__":
    main()
