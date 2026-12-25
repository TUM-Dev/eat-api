import datetime
import json
import sys
from pathlib import Path

import pytest

import main
from entities import Canteen, Dish, Menu, Prices, Week


def test_print_canteens_writes_json_to_stdout(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "--print-canteens"])
    main.main()
    captured = capsys.readouterr()
    assert captured.err == ""
    assert [entry["canteen_id"] for entry in json.loads(captured.out)] == [c.canteen_id for c in Canteen]


def _make_week(menus):
    return Week.to_weeks({menu.menu_date: menu for menu in menus})


def test_jsonify_merges_earlier_days_from_existing_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cache_dir = tmp_path / "cache" / "mensa-garching"
    out_dir = tmp_path / "out" / "mensa-garching"

    mon = datetime.date(2026, 11, 2)
    tue = datetime.date(2026, 11, 3)
    thu = datetime.date(2026, 11, 5)
    fri = datetime.date(2026, 11, 6)

    monkeypatch.setattr(main, "_today_berlin", lambda: mon)

    # First run earlier in the week had Monday, Tuesday, and Thursday
    initial_weeks = _make_week(
        [
            Menu(mon, [Dish("Pasta", Prices(), set(), "Pasta")]),
            Menu(tue, [Dish("Old Tuesday Dish", Prices(), set(), "Fleisch")]),
            Menu(thu, [Dish("Cancelled Thursday Dish", Prices(), set(), "Fleisch")]),
        ]
    )
    main.jsonify(initial_weeks, str(cache_dir), Canteen.MENSA_GARCHING, combine_dishes=True)

    # Later run only has updated Tuesday and Friday (Monday dropped, Thursday cancelled upstream)
    monkeypatch.setattr(main, "_today_berlin", lambda: tue)
    later_weeks = _make_week(
        [
            Menu(tue, [Dish("Updated Tuesday Dish", Prices(), set(), "Fleisch")]),
            Menu(fri, [Dish("Schnitzel", Prices(), set(), "Fleisch")]),
        ]
    )
    main.jsonify(
        later_weeks,
        str(out_dir),
        Canteen.MENSA_GARCHING,
        combine_dishes=True,
        existing_dir=str(cache_dir),
    )

    week_data = json.loads((out_dir / "2026" / "45.json").read_text(encoding="utf-8"))
    assert week_data["version"] == main.JSON_VERSION
    assert [day["date"] for day in week_data["days"]] == ["2026-11-02", "2026-11-03", "2026-11-06"]
    assert [d["name"] for d in week_data["days"][0]["dishes"]] == ["Pasta"]
    assert [d["name"] for d in week_data["days"][1]["dishes"]] == ["Updated Tuesday Dish"]
    assert [d["name"] for d in week_data["days"][2]["dishes"]] == ["Schnitzel"]

    combined_data = json.loads((out_dir / "combined" / "combined.json").read_text(encoding="utf-8"))
    assert [day["date"] for day in combined_data["weeks"][0]["days"]] == [
        "2026-11-02",
        "2026-11-03",
        "2026-11-06",
    ]
    assert "version" not in combined_data["weeks"][0]


def test_jsonify_preserves_earlier_days_in_place_and_ignores_corrupt_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out_dir = tmp_path / "dist" / "mensa-garching"
    mon = datetime.date(2026, 11, 2)
    fri = datetime.date(2026, 11, 6)

    monkeypatch.setattr(main, "_today_berlin", lambda: mon)
    main.jsonify(
        _make_week([Menu(mon, [Dish("Soup", Prices(), set(), "Suppe")])]),
        str(out_dir),
        Canteen.MENSA_GARCHING,
        combine_dishes=False,
    )
    monkeypatch.setattr(main, "_today_berlin", lambda: fri)
    main.jsonify(
        _make_week([Menu(fri, [Dish("Curry", Prices(), set(), "Vegan")])]),
        str(out_dir),
        Canteen.MENSA_GARCHING,
        combine_dishes=False,
    )

    week_data = json.loads((out_dir / "2026" / "45.json").read_text(encoding="utf-8"))
    assert [day["date"] for day in week_data["days"]] == ["2026-11-02", "2026-11-06"]

    # Corrupt existing file should not break writing fresh data
    corrupt_dir = tmp_path / "corrupt"
    (corrupt_dir / "2026").mkdir(parents=True)
    (corrupt_dir / "2026" / "45.json").write_text("{not valid json", encoding="utf-8")

    fresh_out = tmp_path / "fresh"
    main.jsonify(
        _make_week([Menu(fri, [Dish("Curry", Prices(), set(), "Vegan")])]),
        str(fresh_out),
        Canteen.MENSA_GARCHING,
        combine_dishes=False,
        existing_dir=str(corrupt_dir),
    )
    fresh_data = json.loads((fresh_out / "2026" / "45.json").read_text(encoding="utf-8"))
    assert [day["date"] for day in fresh_data["days"]] == ["2026-11-06"]


def test_load_existing_week_days_validates_version_and_dishes(tmp_path: Path) -> None:
    week_file = tmp_path / "45.json"

    # Mismatched schema version should be ignored completely
    week_file.write_text(
        json.dumps({"version": "2.0", "days": [{"date": "2026-11-02", "dishes": []}]}),
        encoding="utf-8",
    )
    assert main.load_existing_week_days(str(week_file)) == []

    # Missing version should also be ignored
    week_file.write_text(
        json.dumps({"days": [{"date": "2026-11-02", "dishes": []}]}),
        encoding="utf-8",
    )
    assert main.load_existing_week_days(str(week_file)) == []

    # Matching version should keep only days with string date and list dishes
    week_file.write_text(
        json.dumps(
            {
                "version": main.JSON_VERSION,
                "days": [
                    {"date": "2026-11-02", "dishes": []},
                    {"date": "2026-11-03"},
                    {"date": "2026-11-04", "dishes": "invalid"},
                    {"date": 123, "dishes": []},
                    {"date": "2026-11-05", "dishes": [{"name": "Pasta"}]},
                ],
            }
        ),
        encoding="utf-8",
    )
    assert [day["date"] for day in main.load_existing_week_days(str(week_file))] == [
        "2026-11-02",
        "2026-11-05",
    ]


def test_merge_week_days_drops_cancelled_future_first_day_and_keeps_same_day_drop() -> None:
    wed = datetime.date(2026, 11, 4)

    # Future week: Monday cancelled before it arrives -> should not stay pinned
    existing_future = [
        {"date": "2026-11-09", "dishes": [{"name": "Cancelled Future Monday"}]},
        {"date": "2026-11-10", "dishes": [{"name": "Old Tuesday"}]},
    ]
    new_future = [
        {"date": "2026-11-10", "dishes": [{"name": "Updated Tuesday"}]},
        {"date": "2026-11-11", "dishes": [{"name": "Wednesday"}]},
    ]
    merged_future = main.merge_week_days(existing_future, new_future, today=wed)
    assert [day["date"] for day in merged_future] == ["2026-11-10", "2026-11-11"]

    # Current week: Wednesday dropped post-lunch before evening run -> should still be preserved (<= today)
    existing_current = [
        {"date": "2026-11-02", "dishes": [{"name": "Monday"}]},
        {"date": "2026-11-04", "dishes": [{"name": "Wednesday"}]},
    ]
    new_current = [
        {"date": "2026-11-05", "dishes": [{"name": "Thursday"}]},
    ]
    merged_current = main.merge_week_days(existing_current, new_current, today=wed)
    assert [day["date"] for day in merged_current] == ["2026-11-02", "2026-11-04", "2026-11-05"]

    # Empty new_days should also respect the cutoff date
    merged_empty = main.merge_week_days(
        [
            {"date": "2026-11-04", "dishes": []},
            {"date": "2026-11-05", "dishes": []},
        ],
        [],
        today=wed,
    )
    assert [day["date"] for day in merged_empty] == ["2026-11-04"]
