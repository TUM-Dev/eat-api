import json
import os.path
import sys
from collections.abc import Sequence
from typing import Protocol

from eat_api import entities
from eat_api.utils import file_util


class JsonSerializable(Protocol):
    def to_json_obj(self) -> dict[str, object]: ...


def enum_to_json(items: Sequence[JsonSerializable]) -> str:
    return json.dumps([item.to_json_obj() for item in items], separators=(",", ":"), ensure_ascii=False)


def write_enum_json(base_dir: str, filename: str, items: Sequence[JsonSerializable]) -> None:
    file_util.write(os.path.join(base_dir, filename), enum_to_json(items))


if __name__ == "__main__":
    base_directory = sys.argv[1] if len(sys.argv) > 1 else "dist/enums"
    if not os.path.exists(base_directory):
        raise FileNotFoundError(f"There is no such directory '{base_directory}'.")
    enum_files: dict[str, Sequence[JsonSerializable]] = {
        "canteens.json": list(entities.Canteen),
        "labels.json": list(entities.Label),
        "languages.json": list(entities.Language),
    }
    for filename, items in enum_files.items():
        write_enum_json(base_directory, filename, items)
