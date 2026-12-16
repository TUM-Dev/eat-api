import json
from datetime import date
from unittest.mock import patch

import pytest

from eat_api.build import build_all
from eat_api.entities import Canteen, Dish, Label, Menu, Price, Prices, Week


def test_build_all_writes_de_en_enums_and_openmensa(tmp_path):
    sample_date = date(2025, 1, 6)
    sample_weeks = Week.to_weeks(
        {
            sample_date: Menu(
                sample_date,
                [Dish("Tagessuppe", Prices(Price(250)), {Label.VEGAN}, "Suppe")],
            ),
        }
    )

    def fake_fetch(canteen: Canteen):
        if canteen in {Canteen.MENSA_GARCHING, Canteen.FMI_BISTRO}:
            return canteen, sample_weeks
        return canteen, None

    cache_file = tmp_path / "cache.json"
    cache_file.write_text(json.dumps({"Tagessuppe": "Soup of the day", "Suppe": "Soup", "Stale": "Old"}))
    dist = tmp_path / "dist"

    with patch("eat_api.build._fetch_canteen", side_effect=fake_fetch):
        build_all(dist, cache_file=cache_file, translate=True, max_workers=2)

    de_all = json.loads((dist / "de/all.json").read_text(encoding="utf-8"))
    assert [c["canteen_id"] for c in de_all["canteens"]] == ["fmi-bistro", "mensa-garching"]
    assert (dist / "de/mensa-garching/2025/02.json").is_file()
    assert (dist / "de/mensa-garching/combined.json").is_file()

    en_all = json.loads((dist / "en/all.json").read_text(encoding="utf-8"))
    assert en_all["canteens"][0]["weeks"][0]["days"][0]["dishes"][0]["name"] == "Soup of the day"
    assert en_all["canteens"][0]["weeks"][0]["days"][0]["dishes"][0]["dish_type"] == "Soup"

    # Stale cache entries are pruned
    pruned_cache = json.loads((dist / "en/translations.json").read_text(encoding="utf-8"))
    assert pruned_cache == {"Suppe": "Soup", "Tagessuppe": "Soup of the day"}

    # OpenMensa generated from already-parsed FMI Bistro menus
    assert (dist / "fmi-bistro/feed.xml").is_file()

    # Enums written cleanly
    assert (dist / "enums/canteens.json").is_file()
    assert (dist / "enums/labels.json").is_file()
    assert (dist / "enums/languages.json").is_file()
    assert not (dist / "canteens.json").exists()


def test_build_all_aborts_when_no_canteen_succeeds(tmp_path):
    dist = tmp_path / "dist"
    (dist / "de").mkdir(parents=True)
    previous = dist / "de/all.json"
    previous.write_text("previous aggregate", encoding="utf-8")

    with (
        patch("eat_api.build._fetch_canteen", side_effect=lambda c: (c, None)),
        pytest.raises(RuntimeError, match="No menus"),
    ):
        build_all(dist, translate=False, max_workers=2)

    assert previous.read_text(encoding="utf-8") == "previous aggregate"
