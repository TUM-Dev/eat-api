# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
from enum import Enum
from typing import ClassVar, Dict, List, Optional, Set, Tuple
from warnings import warn

import requests
from lxml import etree, html

from eat_api.entities import Canteen, Dish, Label, Menu, Price, Prices
from eat_api.parsers.base import DEFAULT_TIMEOUT, MenuParser, ParsingError
from eat_api.utils import util


class StudentenwerkMenuParser(MenuParser):
    canteens = {
        Canteen.MENSA_ARCISSTR,
        Canteen.MENSA_GARCHING,
        Canteen.MENSA_LEOPOLDSTR,
        Canteen.MENSA_LOTHSTR,
        Canteen.MENSA_MARTINSRIED,
        Canteen.MENSA_PASING,
        Canteen.MENSA_OTTOBRUNN,
        Canteen.MENSA_WEIHENSTEPHAN,
        Canteen.STUBISTRO_ARCISSTR,
        Canteen.STUBISTRO_GOETHESTR,
        Canteen.STUBISTRO_BUTENANDSTR,
        Canteen.STUBISTRO_ROSENHEIM,
        Canteen.STUBISTRO_SCHELLINGSTR,
        Canteen.STUBISTRO_MARTINSRIED,
        Canteen.STUCAFE_ADALBERTSTR,
        Canteen.STUCAFE_AKADEMIE_WEIHENSTEPHAN,
        Canteen.STUCAFE_ARCISSTR,
        Canteen.STUCAFE_WEIHENSTEPHAN_MAXIMUS,
        Canteen.STUCAFE_BOLTZMANNSTR,
        Canteen.STUCAFE_CONNOLLYSTR,
        Canteen.STUCAFE_GARCHING,
        Canteen.STUCAFE_KARLSTR,
        Canteen.STUCAFE_PASING,
    }

    # Prices taken from: https://www.studierendenwerk-muenchen-oberbayern.de/gastronomie/preise-und-bezahlung/
    class SelfServiceBasePriceType(Enum):
        VEGETARIAN_SOUP_STEW = (0, 0, 0)
        SAUSAGE = (50, 50, 50)
        MEAT = (100, 100, 100)
        FISH = (150, 150, 150)
        PIZZA_VEGGIE = (450, 500, 600)
        PIZZA_MEAT = (500, 550, 650)

        def __init__(self, p1: int, p2: int, p3: int) -> None:
            self.price = (p1, p2, p3)

    class SelfServicePricePerUnitType(Enum):
        CLASSIC = (90, 115, 160)
        SOUP_STEW = (33, 115, 160)
        PIZZA = (0, 0, 0)

        def __init__(self, students: int, staff: int, guests: int) -> None:
            self.students = students
            self.staff = staff
            self.guests = guests
            self.unit = "100g"

    _label_subclasses: ClassVar[Dict[str, Set[Label]]] = {
        "GQB": {Label.BAVARIA},
        "MSC": {Label.MSC},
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
        "11": {Label.SWEETENERS},
        "13": {Label.COCOA_CONTAINING_GREASE},
        "14": {Label.GELATIN},
        "99": {Label.ALCOHOL},
        "f": {Label.VEGETARIAN},
        "v": {Label.VEGAN},
        "S": {Label.PORK},
        "R": {Label.BEEF},
        "K": {Label.VEAL},
        "Kn": {Label.GARLIC},
        "Ei": {Label.CHICKEN_EGGS},
        "En": {Label.PEANUTS},
        "Fi": {Label.FISH},
        "Gl": {Label.GLUTEN},
        "GlW": {Label.WHEAT},
        "GlR": {Label.RYE},
        "GlG": {Label.BARLEY},
        "GlH": {Label.OAT},
        "GlD": {Label.SPELT},
        "Kr": {Label.SHELLFISH},
        "Lu": {Label.LUPIN},
        "Mi": {Label.MILK, Label.LACTOSE},
        "Sc": {Label.SHELL_FRUITS},
        "ScM": {Label.ALMONDS},
        "ScH": {Label.HAZELNUTS},
        "ScW": {Label.WALNUTS},
        "ScC": {Label.CASHEWS},
        "ScP": {Label.PISTACHIOS},
        "Se": {Label.SESAME},
        "Sf": {Label.MUSTARD},
        "Sl": {Label.CELERY},
        "So": {Label.SOY},
        "Sw": {Label.SULPHURS, Label.SULFITES},
        "Wt": {Label.MOLLUSCS},
    }

    prices_mensa_weihenstephan_mensa_lothstrasse: Dict[str, Prices] = {
        "Studitopf": Prices(Price(100), Price(290), Price(390)),
        "StudiTopf": Prices(Price(100), Price(290), Price(390)),
        "Gericht 1": Prices(Price(295), Price(390), Price(510)),
        "Gericht 2": Prices(Price(335), Price(460), Price(590)),
        "Gericht 3": Prices(Price(365), Price(495), Price(630)),
        "Gericht 4": Prices(Price(415), Price(530), Price(670)),
        "Gericht 5": Prices(Price(465), Price(565), Price(710)),
        "Gericht 6": Prices(Price(525), Price(625), Price(780)),
        "Beilage 1": Prices(Price(80), Price(105), Price(150)),
        "Brot": Prices(Price(80), Price(105), Price(150)),
        "Obst": Prices(Price(80), Price(105), Price(150)),
        "Beilage 2": Prices(Price(90), Price(125), Price(170)),
        "Beilage 3": Prices(Price(110), Price(145), Price(200)),
        "Beilage 4": Prices(Price(160), Price(180), Price(260)),
        "Pizza Veggie": Prices(Price(450), Price(500), Price(600)),
        "Pizza - Veggie": Prices(Price(450), Price(500), Price(600)),
        "Pizza Wurst": Prices(Price(500), Price(550), Price(650)),
        "Pizza - Wurst. Schinken. Fisch. Meeresfrüchte": Prices(Price(500), Price(550), Price(650)),
        "Salatbuffet": Prices(Price(0, 90, "100g"), Price(0, 115, "100g"), Price(0, 160, "100g")),
    }

    base_url: str = (
        "https://www.studierendenwerk-muenchen-oberbayern.de/gastronomie/speiseplan/speiseplan_{url_id}_-de.html"
    )

    @staticmethod
    def __get_self_service_prices(
        base_price_type: SelfServiceBasePriceType,
        price_per_unit_type: SelfServicePricePerUnitType,
    ) -> Prices:
        return Prices(
            Price(base_price_type.price[0], price_per_unit_type.students, price_per_unit_type.unit),
            Price(base_price_type.price[1], price_per_unit_type.staff, price_per_unit_type.unit),
            Price(base_price_type.price[2], price_per_unit_type.guests, price_per_unit_type.unit),
        )

    @staticmethod
    def __get_price(canteen: Canteen, dish: Tuple[str, str, str, str, str], dish_name: str) -> Prices:
        if canteen in {Canteen.MENSA_WEIHENSTEPHAN, Canteen.MENSA_LOTHSTR}:
            if dish[0] == "Pizza":
                pizza_key = "Pizza Wurst" if dish[4] == "0" else "Pizza Veggie"
                return StudentenwerkMenuParser.prices_mensa_weihenstephan_mensa_lothstrasse[pizza_key]
            return StudentenwerkMenuParser.prices_mensa_weihenstephan_mensa_lothstrasse.get(dish[0], Prices())

        is_studitopf = dish[0].lower() == "studitopf"
        if is_studitopf:
            price_per_unit_type = StudentenwerkMenuParser.SelfServicePricePerUnitType.SOUP_STEW
        else:
            price_per_unit_type = StudentenwerkMenuParser.SelfServicePricePerUnitType.CLASSIC

        if not is_studitopf and dish[4] == "0":  # Non-Vegetarian
            if "Fi" in dish[2]:
                base_price_type = StudentenwerkMenuParser.SelfServiceBasePriceType.FISH
            elif "wurst" in dish_name.lower() or "würstchen" in dish_name.lower():
                base_price_type = StudentenwerkMenuParser.SelfServiceBasePriceType.SAUSAGE
            else:
                base_price_type = StudentenwerkMenuParser.SelfServiceBasePriceType.MEAT
        else:
            base_price_type = StudentenwerkMenuParser.SelfServiceBasePriceType.VEGETARIAN_SOUP_STEW

        if dish[0] == "Pizza":
            price_per_unit_type = StudentenwerkMenuParser.SelfServicePricePerUnitType.PIZZA
            if dish[4] == "0":
                base_price_type = StudentenwerkMenuParser.SelfServiceBasePriceType.PIZZA_MEAT
            else:
                base_price_type = StudentenwerkMenuParser.SelfServiceBasePriceType.PIZZA_VEGGIE
        return StudentenwerkMenuParser.__get_self_service_prices(base_price_type, price_per_unit_type)

    def parse(self, canteen: Canteen) -> Optional[Dict[datetime.date, Menu]]:
        menus: Dict[datetime.date, Menu] = {}
        page_link = self.base_url.format(url_id=canteen.url_id)
        try:
            page = requests.get(page_link, timeout=DEFAULT_TIMEOUT)
            page.raise_for_status()
            tree = html.fromstring(page.content)
        except (requests.RequestException, etree.ParserError) as exc:
            warn(f"Could not fetch menu for {canteen.canteen_id} from {page_link}: {exc}")
            return menus

        html_menus = self.get_daily_menus_as_html(tree)
        if not html_menus:
            warn(f"No daily menus found for {canteen.canteen_id} at {page_link}")
        for html_menu in html_menus:
            try:
                menu = self.get_menu(html_menu, canteen)
            except (ValueError, IndexError, ParsingError) as exc:
                warn(f"Could not parse a daily menu for {canteen.canteen_id}: {exc}")
                continue
            if menu:
                menus[menu.menu_date] = menu
        return menus

    def get_menu(self, page: html.Element, canteen: Canteen) -> Optional[Menu]:
        date = self.extract_date_from_html(page)
        if date is None:
            return None
        return Menu(date, self.__parse_dishes(page, canteen))

    @staticmethod
    def extract_date_from_html(tree: html.Element) -> Optional[datetime.date]:
        date_strings = tree.xpath(
            ".//div[contains(concat(' ', normalize-space(@class), ' '), ' c-schedule__header ')]//strong/text()",
        )
        if not date_strings:
            warn("Missing date in daily menu")
            return None
        date_str = date_strings[0].strip()
        try:
            return util.parse_date(date_str)
        except ValueError:
            warn(f"Error during parsing date from html page. Problematic date: {date_str}")
            return None

    @staticmethod
    def get_daily_menus_as_html(tree: html.Element) -> List[html.Element]:
        daily_menus: List[html.Element] = tree.xpath(
            "//div[contains(concat(' ', normalize-space(@class), ' '), ' c-schedule__item ')]",
        )
        return daily_menus

    @staticmethod
    def __parse_dishes(menu_html: html.Element, canteen: Canteen) -> List[Dish]:
        # Read each dish as a unit: missing attributes must not shift labels onto another dish.
        dishes_dict: Dict[str, Tuple[str, str, str, str, str]] = {}
        current_type = ""
        name_counts: Dict[str, int] = {}
        for row in menu_html.xpath(
            ".//li[contains(concat(' ', normalize-space(@class), ' '), ' c-menu-dish-list__item ')]",
        ):
            titles = row.xpath(".//p[contains(concat(' ', normalize-space(@class), ' '), ' c-menu-dish__title ')]")
            if not titles:
                continue
            name = " ".join(titles[0].text_content().split())
            if not name:
                continue
            types = row.xpath(".//span[contains(concat(' ', normalize-space(@class), ' '), ' stwm-artname ')]")
            if types and types[0].text_content().strip():
                current_type = types[0].text_content().strip()
            name_counts[name] = name_counts.get(name, 0) + 1
            if name_counts[name] > 1:
                name = f"{name} ({name_counts[name]})"
            dishes_dict[name] = (
                current_type,
                row.get("data-essen-zusatz", ""),
                row.get("data-essen-allergene", ""),
                row.get("data-essen-typ", ""),
                row.get("data-essen-fleischlos", ""),
            )

        dishes: List[Dish] = []
        for dish_name, values in dishes_dict.items():
            dish_type, additional_marker, allergen_marker, type_marker, meatless_marker = values
            labels = set()
            labels |= StudentenwerkMenuParser._parse_label(additional_marker)
            labels |= StudentenwerkMenuParser._parse_label(allergen_marker)
            labels |= StudentenwerkMenuParser._parse_label(type_marker)
            StudentenwerkMenuParser.__add_diet(labels, meatless_marker)
            if dish_type == "Beilagen":
                prices = StudentenwerkMenuParser.__get_self_service_prices(
                    StudentenwerkMenuParser.SelfServiceBasePriceType.VEGETARIAN_SOUP_STEW,
                    StudentenwerkMenuParser.SelfServicePricePerUnitType.CLASSIC,
                )
            else:
                prices = StudentenwerkMenuParser.__get_price(canteen, values, dish_name)
            dishes.append(Dish(dish_name, prices, labels, dish_type))

        return dishes

    @staticmethod
    def __add_diet(labels: Set[Label], diet_str: str) -> None:
        if diet_str == "0":
            if Label.FISH not in labels:
                labels |= {Label.MEAT}
        elif diet_str == "1":
            labels |= {Label.VEGETARIAN}
        elif diet_str == "2":
            labels |= {Label.VEGAN}
        Label.add_supertype_labels(labels)
