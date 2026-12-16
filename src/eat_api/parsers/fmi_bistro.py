# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
import re
from enum import Enum
from typing import ClassVar, Dict, List, Optional, Set, Tuple
from urllib.parse import unquote, urljoin
from warnings import warn

import requests
from lxml import etree, html

from eat_api.entities import Canteen, Dish, Label, Menu, Price, Prices, Week
from eat_api.parsers.base import DEFAULT_TIMEOUT, MenuParser, ParsingError, pdf_to_text


class FMIBistroMenuParser(MenuParser):
    url = "https://www.wilhelm-gastronomie.de/.cm4all/mediadb/Speiseplan_Garching_KW{calendar_week}_{year}.pdf"
    menu_page_url = "https://www.wilhelm-gastronomie.de/Uni-Gastronomie/"
    GUEST_SURCHARGE_CENTS = 80

    canteens = {Canteen.FMI_BISTRO}

    class DishType(Enum):
        SOUP = "Suppe"
        MEAT = "Fleisch"
        VEGETARIAN = "Vegetarisch"
        VEGAN = "Vegan"

    _label_subclasses: ClassVar[Dict[str, Set[Label]]] = {
        "a": {Label.GLUTEN},
        "aW": {Label.WHEAT},
        "aR": {Label.RYE},
        "aG": {Label.BARLEY},
        "aH": {Label.OAT},
        "aD": {Label.SPELT},
        "aHy": {Label.HYBRIDS},
        "b": {Label.SHELLFISH},
        "c": {Label.CHICKEN_EGGS},
        "d": {Label.FISH},
        "e": {Label.PEANUTS},
        "f": {Label.SOY},
        "g": {Label.MILK},
        "u": {Label.LACTOSE},
        "h": {Label.SHELL_FRUITS},
        "hMn": {Label.ALMONDS},
        "hH": {Label.HAZELNUTS},
        "hW": {Label.WALNUTS},
        "hK": {Label.CASHEWS},
        "hPe": {Label.PECAN},
        "hPi": {Label.PISTACHIOS},
        "hQ": {Label.MACADAMIA},
        "i": {Label.CELERY},
        "j": {Label.MUSTARD},
        "k": {Label.SESAME},
        "l": {Label.SULFITES, Label.SULPHURS},
        "m": {Label.LUPIN},
        "n": {Label.MOLLUSCS},
    }

    @staticmethod
    def get_pdf_links(tree: html.Element, page_url: str) -> Dict[Tuple[int, int], str]:
        links: Dict[Tuple[int, int], str] = {}
        for href in tree.xpath("//a/@href"):
            match = re.search(r"Speiseplan_Garching_KW(\d{1,2})_(\d{4})\.pdf(?:[?#]|$)", unquote(href), re.IGNORECASE)
            if match:
                calendar_week, year = map(int, match.groups())
                if 1 <= calendar_week <= 53:
                    links[(year, calendar_week)] = urljoin(page_url, href)
        return links

    def parse(self, canteen: Canteen) -> Optional[Dict[datetime.date, Menu]]:
        today = datetime.date.today()
        years_and_calendar_weeks = [today.isocalendar(), (today + datetime.timedelta(days=7)).isocalendar()]
        menus: Dict[datetime.date, Menu] = {}
        pdf_links: Dict[Tuple[int, int], str] = {}
        try:
            page = requests.get(self.menu_page_url, timeout=DEFAULT_TIMEOUT)
            page.raise_for_status()
            pdf_links = self.get_pdf_links(html.fromstring(page.content), page.url)
        except (requests.RequestException, etree.ParserError) as exc:
            warn(f"Could not discover FMI menu PDFs at {self.menu_page_url}: {exc}")

        for year, calendar_week, _ in years_and_calendar_weeks:
            # Prefer the published link, including its path and query parameters.
            pdf_url = pdf_links.get((year, calendar_week), self.url.format(calendar_week=calendar_week, year=year))
            try:
                page = requests.get(pdf_url, timeout=DEFAULT_TIMEOUT)
                page.raise_for_status()
                text = pdf_to_text(page.content)
                parsed_menus = self.get_menus(text, year, calendar_week)
                if not parsed_menus:
                    raise ParsingError("PDF contains no readable menus")
                menus.update(parsed_menus)
            except (requests.RequestException, OSError, ValueError, ParsingError) as exc:
                warn(f"FMI menu unavailable for {year}-W{calendar_week:02d} at {pdf_url}: {exc}")
        return menus

    def get_menus(self, text: str, year: int, calendar_week: int) -> Dict[datetime.date, Menu]:
        menus: Dict[datetime.date, Menu] = {}

        lines, menu_end, menu_start = self.__get_relevant_text(text)

        for date in Week.get_non_weekend_days_for_calendar_week(year, calendar_week):
            dishes: List[Dish] = []
            dish_title_parts: List[str] = []
            dish_type_iterator = iter(FMIBistroMenuParser.DishType)

            for line in lines:
                if "€" not in line:
                    dish_title_part = self.__extract_dish_title_part(line, date.weekday())
                    if dish_title_part:
                        dish_title_parts.append(dish_title_part)
                else:
                    try:
                        dish_type = next(dish_type_iterator)
                    except StopIteration as e:
                        raise ParsingError(
                            f"Only 4 lines in the lines from {menu_start}-{menu_end} are expected to"
                            f" contain the '€' sign.",
                        ) from e
                    label_str_and_price_optional = self.__get_label_str_and_price(date.weekday(), line)
                    if label_str_and_price_optional is None:
                        break
                    label_str, price_cents = label_str_and_price_optional
                    dish_prices = Prices(
                        Price(price_cents),
                        Price(price_cents),
                        Price(price_cents + self.GUEST_SURCHARGE_CENTS),
                    )
                    labels = FMIBistroMenuParser._parse_label(label_str)

                    dish_title = re.sub(r"\s+", " ", " ".join(dish_title_parts))
                    dishes.append(Dish(dish_title, dish_prices, labels, dish_type.value))
                    dish_title_parts = []
            if dishes:
                menus[date] = Menu(date, dishes)
        return menus

    def __extract_dish_title_part(self, line: str, weekday_index: int) -> Optional[str]:
        estimated_column_length = 49
        estimated_column_begin = weekday_index * estimated_column_length
        estimated_column_end = min(estimated_column_begin + estimated_column_length, len(line))
        if abs(estimated_column_end - len(line)) < 5:
            estimated_column_end = len(line)
        try:
            return str(re.findall(r"\S+(?:\s+\S+)*", line[estimated_column_begin:estimated_column_end])[0])
        except IndexError:
            return None

    def __get_relevant_text(self, text: str) -> Tuple[List[str], int, int]:
        ignore_line_words = {
            "",
            "suppe",
            "meat",
            "&",
            "grill",
            "vegan*",
            "veggie",
        }
        ignore_line_regex = r"(\s*" + r"|\s*".join(ignore_line_words) + r"\s*)"

        lines: List[str] = []
        menu_start = 4
        menu_end = -18
        for line in text.splitlines()[menu_start:menu_end]:
            if re.fullmatch(ignore_line_regex, line, re.IGNORECASE):
                continue
            lines.append(line[13:])
        return lines, menu_end, menu_start

    def __get_label_str_and_price(self, column_index: int, line: str) -> Optional[Tuple[str, int]]:
        estimated_column_length = int(len(line) / 5)
        estimated_column_begin = column_index * estimated_column_length
        estimated_column_end = min(estimated_column_begin + estimated_column_length, len(line))
        delta = 15
        try:
            price_str = re.findall(
                r"\d+(?:,\d+)?",
                line[estimated_column_end - delta : min(estimated_column_end + delta, len(line))],
            )[0]
        except IndexError:
            return None
        price_cents = Price.parse_cents(price_str)
        try:
            labels_str = re.findall(
                r"[A-Za-z](?:,[A-Za-z]+)*",
                line[max(estimated_column_begin - delta, 0) : estimated_column_begin + delta],
            )[0]
        except IndexError:
            labels_str = ""
        return labels_str, price_cents
