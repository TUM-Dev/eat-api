import json
import sys

from eat_api import main
from eat_api.entities import Canteen


def test_print_canteens_writes_json_to_stdout(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "--print-canteens"])
    main.main()
    captured = capsys.readouterr()
    assert captured.err == ""
    assert [entry["canteen_id"] for entry in json.loads(captured.out)] == [c.canteen_id for c in Canteen]
