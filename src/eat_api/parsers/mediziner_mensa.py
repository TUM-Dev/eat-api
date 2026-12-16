# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
import re
import unicodedata
from typing import ClassVar, Dict, Optional, Set
from warnings import warn

import requests
from lxml import etree, html

from eat_api.entities import Canteen, Dish, Label, Menu, Price, Prices
from eat_api.parsers.base import DEFAULT_TIMEOUT, MenuParser, ParsingError, pdf_to_text


class MedizinerMensaMenuParser(MenuParser):
    canteens = {Canteen.MEDIZINER_MENSA}

    start_page_url = "https://www.sv.tum.de/med/startseite/"
    base_url = "https://www.sv.tum.de"
    labels_regex = r"(\s([A-C]|[E-H]|[K-P]|[R-Z]|[1-9])(,([A-C]|[E-H]|[K-P]|[R-Z]|[1-9]))*(\s|\Z))"
    price_regex = r"(\d+(,(\d){2})\s?€)"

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
        "A": {Label.ALCOHOL},
        "B": {Label.GLUTEN},
        "C": {Label.SHELLFISH},
        "E": {Label.FISH},
        "F": {Label.FISH},
        "G": {Label.POULTRY},
        "H": {Label.PEANUTS},
        "K": {Label.VEAL},
        "L": {Label.LAMB},
        "M": {Label.SOY},
        "N": {Label.MILK, Label.LACTOSE},
        "O": {Label.SHELL_FRUITS},
        "P": {Label.CELERY},
        "R": {Label.BEEF},
        "S": {Label.PORK},
        "T": {Label.MUSTARD},
        "U": {Label.SESAME},
        "V": {Label.SULPHURS, Label.SULFITES},
        "W": {Label.WILD_MEAT},
        "X": {Label.LUPIN},
        "Y": {Label.CHICKEN_EGGS},
        "Z": {Label.MOLLUSCS},
    }

    def parse_dish(self, dish_str: str, dish_type: str = "Tagesgericht") -> Dish:
        labels: Set[Label] = set()
        matches = re.findall(self.labels_regex, dish_str)
        while matches:
            for match in matches:
                if match:
                    labels |= MedizinerMensaMenuParser._parse_label(match[0])
            dish_str = re.sub(self.labels_regex, " ", dish_str)
            matches = re.findall(self.labels_regex, dish_str)
        dish_str = re.sub(r"\s+", " ", dish_str).strip()
        dish_str = dish_str.replace(" , ", ", ")

        dish_price = Prices()
        for match in re.findall(self.price_regex, dish_str):
            if match:
                dish_price = Prices(Price(Price.parse_cents(match[0])))
        dish_str = re.sub(self.price_regex, "", dish_str)

        return Dish(dish_str, dish_price, labels, dish_type)

    def parse(self, canteen: Canteen) -> Optional[Dict[datetime.date, Menu]]:
        try:
            page = requests.get(self.start_page_url, timeout=DEFAULT_TIMEOUT)
            page.raise_for_status()
            tree = html.fromstring(page.content)
        except (requests.RequestException, etree.ParserError) as exc:
            warn(f"Could not fetch Mediziner Mensa start page {self.start_page_url}: {exc}")
            return None

        xpath_query = tree.xpath("//a[contains(@href, 'Mensaplan/KW_')]/@href")
        if len(xpath_query) != 1:
            return None
        pdf_url = self.base_url + xpath_query[0]

        # Example PDF-name: "KW_44_Herbst_4_Mensa_2018.pdf" or "KW_50_Winter_1_Mensa_-2018.pdf"
        pdf_name = pdf_url.split("/")[-1]
        wn_year_match = re.search(r"KW_([1-9]+\d*)_.*_-?(\d+).*", pdf_name, re.IGNORECASE)
        if not wn_year_match:
            raise ParsingError(f"year-week-parsing failed for PDF {pdf_name}")
        week_number = int(wn_year_match.group(1))

        year_raw = int(wn_year_match.group(2))
        if len(str(year_raw)) not in {2, 4}:
            raise ParsingError(f"year-parsing failed for PDF {pdf_name}. parsed-year={year_raw}")
        year = 2000 + year_raw if len(str(year_raw)) == 2 else year_raw

        try:
            response = requests.get(pdf_url, timeout=DEFAULT_TIMEOUT)
            response.raise_for_status()
            data = pdf_to_text(response.content, first_page_only=True)
        except (requests.RequestException, OSError, ParsingError) as exc:
            warn(f"Could not fetch or convert Mediziner Mensa PDF {pdf_url}: {exc}")
            return None

        return self.get_menus(data, year, week_number)

    def get_menus(self, text: str, year: int, week_number: int) -> Optional[Dict[datetime.date, Menu]]:
        lines = text.splitlines()

        # Dish types sit on the last non-empty line before the first "***..." delimiter.
        dish_types_line = ""
        last_non_empty_line = -1
        for i, line in enumerate(lines):
            if "***" in line:
                if last_non_empty_line >= 0:
                    dish_types_line = lines[last_non_empty_line]
                break
            if line:
                last_non_empty_line = i
        dish_types = [dt for dt in re.split(r"\s{2,}", dish_types_line) if dt]

        start_idx = next((idx for idx, line in enumerate(lines) if "Montag" in line), len(lines))
        lines = lines[start_idx:]

        # Everything below the last ***-delimiter is Zusatzstoffe and Allergene.
        last_relevant_line = len(lines)
        for index, line in enumerate(lines):
            if "***" in line:
                last_relevant_line = index
        lines = lines[:last_relevant_line]

        weekday_names = {"", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"}
        days_list = [
            d
            for d in re.split(
                r"(Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag),\s\d{1,2}.\d{1,2}.\d{4}",
                "\n".join(lines).replace("*", "").strip(),
            )
            if d not in weekday_names
        ]
        if len(days_list) != 7:
            return None

        days = dict(zip(["mon", "tue", "wed", "thu", "fri", "sat", "sun"], days_list, strict=True))

        menus: Dict[datetime.date, Menu] = {}
        for key, day in days.items():
            day_lines = unicodedata.normalize("NFKC", day).splitlines(True)
            soup_str = "".join(day_line[:36].strip() + "\n" for day_line in day_lines)
            mains_str = "".join(day_line[40:100].strip() + "\n" for day_line in day_lines)

            soup_str = soup_str.replace("-\n", "").strip().replace("\n", " ")
            soup_type = dish_types[0] if dish_types else "Suppe"
            soup = self.parse_dish(soup_str, dish_type=soup_type)
            dishes = [soup] if soup.name not in {"", "Feiertag"} else []

            dish_type = dish_types[1] if len(dish_types) > 1 else "Tagesgericht"

            # https://regex101.com/r/MDFu1Z/1
            for dish_str in re.split(r"(\n{2,}|(?<!mit)\n(?=[A-Z]))", mains_str):
                if "Extraessen" in dish_str:
                    dish_type = "Extraessen"
                    continue
                dish_str = dish_str.strip().replace("\n", " ")
                dish = self.parse_dish(dish_str, dish_type=dish_type)
                clean_name = dish.name.strip()
                if clean_name not in {"", "Feiertag"}:
                    dishes.append(Dish(clean_name, dish.prices, dish.labels, dish.dish_type))

            date = self.get_date(year, week_number, self.weekday_positions[key])
            menu = Menu(date, dishes)
            menu.remove_duplicates()
            menus[date] = menu

        return menus
