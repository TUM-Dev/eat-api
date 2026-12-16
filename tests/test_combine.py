import json

import pytest

from scripts import combine


def write_menu(directory, canteen_id, weeks):
    path = directory / canteen_id / "combined/combined.json"
    path.parent.mkdir(parents=True)
    menu = {"canteen_id": canteen_id, "weeks": weeks}
    path.write_text(json.dumps(menu))
    return menu


def test_combine_keeps_successful_canteens(tmp_path):
    directory = tmp_path / "dist"
    write_menu(directory, "unavailable", [])
    menu = write_menu(directory, "available", [{"number": 1, "year": 2025, "days": [{"date": "2025-01-01"}]}])
    combine.main(directory)
    assert json.loads((directory / "all.json").read_text()) == {"canteens": [menu]}


@pytest.mark.parametrize("empty_file", [False, True])
def test_combine_aborts_when_no_canteen_succeeded(tmp_path, empty_file):
    directory = tmp_path / "dist"
    directory.mkdir()
    previous = directory / "all.json"
    previous.write_text("previous aggregate")
    if empty_file:
        write_menu(directory, "unavailable", [])
    with pytest.raises(SystemExit, match="No menus"):
        combine.main(directory)
    assert previous.read_text() == "previous aggregate"
