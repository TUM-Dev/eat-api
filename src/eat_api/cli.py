# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse

from eat_api.entities import Canteen


def parse_cli_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="eat-api")
    action_group = parser.add_mutually_exclusive_group(required=True)
    canteen_choices = [c.name for c in Canteen] + [c.canteen_id for c in Canteen]
    action_group.add_argument(
        "-p",
        "--parse",
        metavar="CANTEEN",
        dest="canteen",
        choices=canteen_choices,
        help="the canteen you want to eat at",
    )
    action_group.add_argument(
        "--canteen-ids",
        action="store_true",
        help="prints all available canteen IDs to stdout with a new line after each canteen",
    )
    action_group.add_argument(
        "--print-canteens",
        action="store_true",
        help="prints all available canteens formatted as JSON",
    )
    action_group.add_argument(
        "--build",
        metavar="PATH",
        help="fetch all canteens, translate, generate OpenMensa & enums, and write to PATH",
    )

    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "-j",
        "--jsonify",
        help="directory for JSON output",
        metavar="PATH",
    )
    output_group.add_argument(
        "--openmensa",
        help="directory for OpenMensa XML output",
        metavar="PATH",
    )
    output_group.add_argument(
        "-d",
        "--date",
        help="date (DD.MM.YYYY) of the day of which you want to get the menu",
    )

    parser.add_argument(
        "-c",
        "--combine",
        action="store_true",
        help='only for jsonify: creates a "combined.json" file containing all dishes for the canteen specified',
    )
    parser.add_argument(
        "--cache-file",
        metavar="PATH",
        help="only for --build: path to an existing translations.json cache file",
    )
    parser.add_argument(
        "--no-translate",
        action="store_true",
        help="only for --build: skip English translation",
    )

    args = parser.parse_args(argv)
    if args.combine and args.jsonify is None:
        parser.error("--combine can only be used together with --jsonify")
    return args
