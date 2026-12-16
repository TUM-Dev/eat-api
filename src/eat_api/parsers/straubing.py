# -*- coding: utf-8 -*-
from __future__ import annotations

import csv
import datetime
from typing import ClassVar, Dict, List, Optional, Set
from warnings import warn

import requests

from eat_api.entities import Canteen, Dish, Label, Menu, Price, Prices
from eat_api.parsers.base import DEFAULT_TIMEOUT, MenuParser
from eat_api.utils import util


class StraubingMensaMenuParser(MenuParser):
    url = "https://www.stwno.de/infomax/daten-extern/csv/HS-SR/{calendar_week}.csv"
    canteens = {Canteen.MENSA_STRAUBING}

    _label_subclasses: ClassVar[Dict[str, Set[Label]]] = {
        "1": {Label.DYESTUFF},
        "2": {Label.PRESERVATIVES},
        "3": {Label.ANTIOXIDANTS},
        "4": {Label.FLAVOR_ENHANCER},
        "5": {Label.SULPHURS},
        "6": {Label.DYESTUFF},
        "7": {Label.WAXED},
        "8": {Label.PHOSPHATES},
        "9": {Label.SWEETENERS},
        "10": {Label.PHENYLALANINE},
        "16": {Label.SULFITES},
        "17": {Label.PHENYLALANINE},
        "AA": {Label.WHEAT},
        "AB": {Label.RYE},
        "AC": {Label.BARLEY},
        "AD": {Label.OAT},
        "AE": {Label.SPELT},
        "AF": {Label.GLUTEN},
        "B": {Label.SHELLFISH},
        "C": {Label.CHICKEN_EGGS},
        "D": {Label.FISH},
        "E": {Label.PEANUTS},
        "F": {Label.SOY},
        "G": {Label.MILK},
        "HA": {Label.ALMONDS},
        "HB": {Label.HAZELNUTS},
        "HC": {Label.WALNUTS},
        "HD": {Label.CASHEWS},
        "HE": {Label.PECAN},
        "HG": {Label.PISTACHIOS},
        "HH": {Label.MACADAMIA},
        "I": {Label.CELERY},
        "J": {Label.MUSTARD},
        "K": {Label.SESAME},
        "L": {Label.SULPHURS, Label.SULFITES},
        "M": {Label.LUPIN},
        "N": {Label.MOLLUSCS},
    }

    def parse(self, canteen: Canteen) -> Optional[Dict[datetime.date, Menu]]:
        menus: Dict[datetime.date, Menu] = {}

        today = datetime.date.today()
        week_cursor = today
        max_weeks = 10

        # Advance by 7 days so ISO week numbers wrap cleanly across year boundaries.
        for _ in range(max_weeks):
            _, calendar_week, _ = week_cursor.isocalendar()
            page_url = self.url.format(calendar_week=calendar_week)
            try:
                page = requests.get(page_url, timeout=DEFAULT_TIMEOUT)
            except requests.RequestException as exc:
                warn(f"Could not fetch Straubing menu for week {calendar_week} from {page_url}: {exc}")
                break

            if not page.ok:
                break

            decoded_content = page.content.decode("cp1252")
            rows = self.parse_csv(decoded_content)
            if not rows:
                break

            date = util.parse_date(rows[0][0])
            # Abort if the fetched CSV is from a previous year (more than one week ago).
            if date < (today - datetime.timedelta(days=7)):
                break

            menus.update(self.parse_menu(rows))
            week_cursor += datetime.timedelta(days=7)

        return menus

    @staticmethod
    def parse_csv(csv_string: str) -> List[List[str]]:
        cr = csv.reader(csv_string.splitlines(), delimiter=";")
        content = list(cr)
        return content[1:]

    def parse_menu(self, rows: List[List[str]]) -> Dict[datetime.date, Menu]:
        if not rows:
            return {}
        menus: Dict[datetime.date, Menu] = {}

        date = util.parse_date(rows[0][0])
        dishes: List[Dish] = []

        for row in rows:
            dish_date = util.parse_date(row[0])
            if date != dish_date:
                menus[date] = Menu(date, dishes)
                date = dish_date
                dishes = []

            dishes.append(self.parse_dish(row))

        menus[date] = Menu(date, dishes)
        return menus

    def parse_dish(self, data: List[str]) -> Dish:
        labels: Set[Label] = set()

        title = data[3]
        bracket = title.rfind("(")

        if bracket != -1:
            labels.update(self._parse_label(title[bracket:].replace("(", "").replace(")", "")))
            title = title[:bracket].strip()

        prices = Prices(
            Price(Price.parse_cents(data[6])),
            Price(Price.parse_cents(data[7])),
            Price(Price.parse_cents(data[8])),
        )
        dish_type = data[2]
        labels.update(self._marks_to_labels(data[4]))

        return Dish(title, prices, labels, dish_type)

    @classmethod
    def _marks_to_labels(cls, marks: str) -> Set[Label]:
        mark_to_label = {
            "VG": [Label.VEGAN, Label.VEGETARIAN],
            "V": [Label.VEGETARIAN],
            "G": [Label.POULTRY],
            "S": [Label.PORK],
            "A": [Label.ALCOHOL],
            "F": [Label.FISH],
            "R": [Label.BEEF],
            "L": [Label.LAMB],
            "W": [Label.WILD_MEAT],
        }

        labels: Set[Label] = set()
        for mark in marks.split(","):
            labels.update(mark_to_label.get(mark, []))
        Label.add_supertype_labels(labels)
        return labels
