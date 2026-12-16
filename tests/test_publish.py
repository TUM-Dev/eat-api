import sys
from unittest.mock import patch

import pytest
import requests

from eat_api import main


@pytest.mark.parametrize("output", [["-j", "dist", "-c"], ["--openmensa", "dist"]])
def test_failed_fetch_preserves_previous_output(monkeypatch, tmp_path, output):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["main.py", "-p", "mensa-garching", *output])
    combined = tmp_path / "dist/combined.json"
    combined.parent.mkdir(parents=True)
    combined.write_text("previous menu")
    with (
        patch("eat_api.parsers.studentenwerk.requests.get", side_effect=requests.HTTPError("503")),
        pytest.warns(UserWarning, match="Could not fetch menu"),
        pytest.raises(SystemExit, match="mensa-garching"),
    ):
        main.main()
    assert combined.read_text() == "previous menu"
    assert not (tmp_path / "dist/feed.xml").exists()
