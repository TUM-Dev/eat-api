#!/bin/python3
import json
import os
import sys
from pathlib import Path


def main(directory: Path = Path("dist")) -> None:
    canteens = []
    for path in sorted(directory.glob("*/combined/combined.json")):
        with path.open(encoding="utf-8") as source:
            menu = json.load(source)
        if menu["weeks"]:
            canteens.append(menu)
        else:
            print(f"Skipping empty menu in {path}", file=sys.stderr)

    if not canteens:
        sys.exit("No menus available. Refusing to publish an empty all.json.")

    with (directory / "all.json").open("w", encoding="utf-8") as output:
        json.dump({"canteens": canteens}, output, separators=(",", ":"), ensure_ascii=False)


if __name__ == "__main__":
    main(Path(os.environ.get("OUT_DIR", "dist")))
