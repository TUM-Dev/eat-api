# -*- coding: utf-8 -*-
import logging
import sys
from pathlib import Path
from typing import Dict, Optional

from eat_api import cli
from eat_api.build import JSON_VERSION, build_all, enum_to_json, write_canteen_json
from eat_api.entities import Canteen, Week
from eat_api.openmensa import write_openmensa_feed
from eat_api.parsers import MenuParser
from eat_api.utils import util

__all__ = ["JSON_VERSION", "get_menu_parsing_strategy", "jsonify", "main"]


def get_menu_parsing_strategy(canteen: Canteen) -> Optional[MenuParser]:
    return MenuParser.for_canteen(canteen)


def jsonify(weeks: Dict[tuple[int, int], Week], directory: str, canteen: Canteen, combine_dishes: bool) -> None:
    write_canteen_json(weeks, Path(directory), canteen, combine=combine_dishes)


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    # get command line args
    args = cli.parse_cli_args(argv)

    if args.print_canteens:
        print(enum_to_json(list(Canteen)))
        return
    if args.canteen_ids:
        for c in list(Canteen):
            print(c.canteen_id)
        sys.exit()
    if args.build is not None:
        cache_file = Path(args.cache_file) if args.cache_file else None
        try:
            build_all(Path(args.build), cache_file=cache_file, translate=not args.no_translate)
        except RuntimeError as exc:
            sys.exit(str(exc))
        return

    canteen = Canteen.get_canteen_by_str(args.canteen)
    # get required parser
    parser = get_menu_parsing_strategy(canteen)
    if not parser:
        sys.exit("Canteen parser not found")

    menus = parser.parse(canteen)
    if not menus:
        sys.exit(f"Could not retrieve menus for {canteen.canteen_id}")

    # if date has been explicitly specified, try to parse it
    menu_date = None
    if args.date is not None:
        try:
            menu_date = util.parse_date(args.date)
        except ValueError:
            print(f"Error during parsing date from command line: {args.date}")
            sys.exit(f"Required format: {util.cli_date_format}")

    # jsonify argument is set
    if args.jsonify is not None:
        weeks = Week.to_weeks(menus)
        jsonify(weeks, args.jsonify, canteen, args.combine)
    elif args.openmensa is not None:
        weeks = Week.to_weeks(menus)
        write_openmensa_feed(weeks, args.openmensa)
    # date argument is set
    elif args.date is not None:
        if menu_date not in menus:
            sys.exit(f"There is no menu for '{canteen}' on {menu_date}!")
        menu = menus[menu_date]
        print(menu)
    # print weeks otherwise
    else:
        for week in Week.to_weeks(menus).values():
            print(week)


if __name__ == "__main__":
    main()
