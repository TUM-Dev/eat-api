import pathlib
import tempfile

import pytest
from syrupy.extensions.json import JSONSnapshotExtension

from eat_api.entities import Canteen
from eat_api.translate import Translator, translate_days, translate_file
from eat_api.utils.file_util import load_ordered_json


class FakeTranslator:
    def __init__(self, translations: dict[str, str]):
        self.translations = translations
        self.prefetched: list[set[str]] = []
        self.translated: list[str] = []

    def prefetch(self, texts: set[str]) -> None:
        self.prefetched.append(set(texts))

    def translate(self, text: str) -> str:
        self.translated.append(text)
        return self.translations[text]


@pytest.fixture
def snapshot_json(snapshot):
    return snapshot.with_defaults(extension_class=JSONSnapshotExtension)


class TestTranslate:
    base_path = pathlib.Path("tests/assets/studentenwerk") / Canteen.MENSA_GARCHING.canteen_id

    def test_week(self, snapshot_json):
        input_file = self.base_path / "for-translation/week_31.json"

        translator = Translator("DUMMY", self.base_path / "for-translation/translations.json")
        translator.load_cache()
        with tempfile.TemporaryDirectory() as temp_dir:
            output = pathlib.Path(temp_dir) / "week_31.json"
            translate_file(input_file, output, translator)
            translated = load_ordered_json(output)

        assert translated == snapshot_json

    def test_combined(self, snapshot_json):
        input_file = self.base_path / "for-translation/combined.json"

        translator = Translator("DUMMY", self.base_path / "for-translation/translations.json")
        translator.load_cache()
        with tempfile.TemporaryDirectory() as temp_dir:
            output = pathlib.Path(temp_dir) / "combined.json"
            translate_file(input_file, output, translator)
            translated = load_ordered_json(output)

        assert translated == snapshot_json

    def test_translate_days_translates_dish_type_in_single_batch(self):
        data = {
            "days": [
                {
                    "dishes": [
                        {"name": "Tagessuppe", "dish_type": "Suppe"},
                        {"name": "Kartoffelbrei", "dish_type": "Beilagen"},
                    ]
                }
            ]
        }
        translator = FakeTranslator(
            {
                "Tagessuppe": "Soup of the day",
                "Suppe": "Soup",
                "Kartoffelbrei": "Mashed potatoes",
                "Beilagen": "Side dishes",
            }
        )

        translate_days(data, translator)

        assert translator.prefetched == [{"Tagessuppe", "Suppe", "Kartoffelbrei", "Beilagen"}]
        assert data["days"][0]["dishes"] == [
            {"name": "Soup of the day", "dish_type": "Soup"},
            {"name": "Mashed potatoes", "dish_type": "Side dishes"},
        ]

    def test_translate_days_preserves_empty_and_missing_dish_type(self):
        data = {
            "days": [
                {
                    "dishes": [
                        {"name": "Tagessuppe", "dish_type": ""},
                        {"name": "Salat"},
                    ]
                }
            ]
        }
        translator = FakeTranslator(
            {
                "Tagessuppe": "Soup of the day",
                "Salat": "Salad",
            }
        )

        translate_days(data, translator)

        assert translator.prefetched == [{"Tagessuppe", "Salat"}]
        assert "" not in translator.translated
        assert data["days"][0]["dishes"] == [
            {"name": "Soup of the day", "dish_type": ""},
            {"name": "Salad"},
        ]
