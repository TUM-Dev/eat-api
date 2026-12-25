# -*- coding: utf-8 -*-
import datetime
import json
import os
import sys
from typing import Any
from zoneinfo import ZoneInfo

import cli
import enum_json_creator
import menu_parser
from entities import Canteen, Week
from openmensa import openmensa
from utils import util

JSON_VERSION: str = "2.1"
"""
The current version of the JSON output.
Should be incremented as soon as the JSON output format changed in any way, shape or form.
"""

BERLIN_TZ = ZoneInfo("Europe/Berlin")


def get_menu_parsing_strategy(canteen: Canteen) -> menu_parser.MenuParser | None:
    parsers = {
        menu_parser.StudentenwerkMenuParser,
        menu_parser.StraubingMensaMenuParser,
        menu_parser.MensaBildungscampusHeilbronnParser,
    }
    # set parsing strategy based on canteen
    for parser in parsers:
        if canteen in parser.canteens:
            return parser()
    return None


def load_existing_week_days(path: str) -> list[dict[str, Any]]:
    if not os.path.isfile(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as infile:
            data = json.load(infile)
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(data, dict) or data.get("version") != JSON_VERSION:
        return []
    days = data.get("days")
    if not isinstance(days, list):
        return []
    return [
        day
        for day in days
        if isinstance(day, dict) and isinstance(day.get("date"), str) and isinstance(day.get("dishes"), list)
    ]


def _today_berlin() -> datetime.date:
    return datetime.datetime.now(BERLIN_TZ).date()


def merge_week_days(
    existing_days: list[dict[str, Any]],
    new_days: list[dict[str, Any]],
    today: datetime.date | None = None,
) -> list[dict[str, Any]]:
    cutoff_date = (today if today is not None else _today_berlin()).isoformat()
    if not new_days:
        return sorted(
            (day for day in existing_days if day["date"] <= cutoff_date),
            key=lambda day: day["date"],
        )
    earliest_new_date = min(day["date"] for day in new_days)
    days_by_date: dict[str, dict[str, Any]] = {
        day["date"]: day for day in existing_days if day["date"] < earliest_new_date and day["date"] <= cutoff_date
    }
    for day in new_days:
        days_by_date[day["date"]] = day
    return [days_by_date[date] for date in sorted(days_by_date)]


def jsonify(
    weeks: dict[tuple[int, int], Week],
    directory: str,
    canteen: Canteen,
    combine_dishes: bool,
    existing_dir: str | None = None,
) -> None:
    today_berlin = _today_berlin()
    merged_weeks: list[dict[str, Any]] = []
    for (year, calendar_week), week in weeks.items():
        # create dir: <year>/
        json_dir = f"{directory}/{year}"
        if not os.path.exists(json_dir):
            os.makedirs(json_dir)

        output_path = f"{json_dir}/{calendar_week:02}.json"
        existing_path = (
            os.path.join(existing_dir, str(year), f"{calendar_week:02}.json")
            if existing_dir is not None
            else output_path
        )

        # convert Week object to JSON and preserve earlier days from the same week
        week_json = week.to_json_obj()
        existing_days = load_existing_week_days(existing_path)
        if existing_days:
            week_json["days"] = merge_week_days(existing_days, week_json["days"], today=today_berlin)
        merged_weeks.append(week_json)

        week_file_json = {**week_json, "version": JSON_VERSION}
        # write JSON to file: <year>/<calendar_week>.json
        with open(output_path, "w", encoding="utf-8") as outfile:
            json.dump(week_file_json, outfile, separators=(",", ":"), ensure_ascii=False)

    # check if combine parameter got set
    if not combine_dishes:
        return
    # the name of the output directory and file
    combined_df_name = "combined"

    # create directory for combined output
    json_dir = f"{directory}/{combined_df_name}"
    if not os.path.exists(json_dir):
        os.makedirs(json_dir)

    # convert all weeks to one JSON object
    weeks_json_all = json.dumps(
        {
            "version": JSON_VERSION,
            "canteen_id": canteen.canteen_id,
            "weeks": merged_weeks,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )

    # write JSON object to file
    with open(f"{json_dir}/{combined_df_name}.json", "w", encoding="utf-8") as outfile:
        json.dump(json.loads(weeks_json_all), outfile, separators=(",", ":"), ensure_ascii=False)


def main():
    # get command line args
    args = cli.parse_cli_args()

    if args.print_canteens:
        print(enum_json_creator.enum_to_api_representation_dict(list(Canteen)))
        return
    if args.canteen_ids:
        for c in list(Canteen):
            print(c.canteen_id)
        sys.exit()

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
        if not os.path.exists(args.jsonify):
            os.makedirs(args.jsonify)
        jsonify(weeks, args.jsonify, canteen, args.combine, existing_dir=args.existing_dir)
    elif args.openmensa is not None:
        weeks = Week.to_weeks(menus)
        if not os.path.exists(args.openmensa):
            os.makedirs(args.openmensa)
        openmensa(weeks, args.openmensa)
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
