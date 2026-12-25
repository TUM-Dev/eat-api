# -*- coding: utf-8 -*-

import argparse

from entities import Canteen


def parse_cli_args():
    parser: argparse.ArgumentParser = argparse.ArgumentParser()
    action_group: argparse._MutuallyExclusiveGroup = parser.add_mutually_exclusive_group(
        required=True,
    )
    action_group.add_argument(
        "-p",
        "--parse",
        metavar="CANTEEN",
        dest="canteen",
        choices=(Canteen._member_names_ + [key.canteen_id for key in Canteen]),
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
        help="prints all available canteens formated as JSON",
    )

    output_group: argparse._MutuallyExclusiveGroup = parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "-j",
        "--jsonify",
        help=(
            "directory for JSON output "
            "(merges earlier days in-place with pre-existing weekly files unless --existing-dir is set)"
        ),
        metavar="PATH",
    )
    output_group.add_argument(
        "--openmensa",
        help="directory for OpenMensa XML output",
        metavar="PATH",
    )
    output_group.add_argument("-d", "--date", help="date (DD.MM.YYYY) of the day of which you want to get the menu")

    parser.add_argument(
        "-c",
        "--combine",
        action="store_true",
        help='only for jsonify: creates a "combined.json" file containing all dishes for the canteen specified',
    )
    parser.add_argument(
        "--existing-dir",
        metavar="PATH",
        help=(
            "only for jsonify: directory with previously generated weekly JSON files to merge earlier days from "
            "(defaults to the --jsonify output directory)"
        ),
    )
    return parser.parse_args()
