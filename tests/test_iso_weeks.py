import json
from datetime import date

from eat_api import main
from eat_api.entities import Canteen, Menu, Week


def test_weekly_files_use_iso_year_and_week(tmp_path):
    dates = [date(2024, 1, 1), date(2024, 12, 30), date(2025, 1, 1), date(2027, 1, 1), date(2023, 1, 1)]
    weeks = Week.to_weeks({day: Menu(day, []) for day in dates})
    main.jsonify(weeks, str(tmp_path), Canteen.MENSA_GARCHING, True)

    expected = {
        (2024, 1): ["2024-01-01"],
        (2025, 1): ["2024-12-30", "2025-01-01"],
        (2026, 53): ["2027-01-01"],
        (2022, 52): ["2023-01-01"],
    }
    combined = json.loads((tmp_path / "combined/combined.json").read_text())
    assert len(combined["weeks"]) == len(expected)
    for (year, number), days in expected.items():
        week = json.loads((tmp_path / f"{year}/{number:02d}.json").read_text())
        assert (week["year"], week["number"]) == (year, number)
        assert [day["date"] for day in week["days"]] == days
        week.pop("version")
        assert week in combined["weeks"]
