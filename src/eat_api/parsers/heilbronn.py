# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional
from warnings import warn

import requests

from eat_api.entities import Canteen, Dish, Menu, Price, Prices
from eat_api.parsers.base import DEFAULT_TIMEOUT, MenuParser


class MensaBildungscampusHeilbronnParser(MenuParser):
    base_url = "https://openmensa.org/api/v2/canteens/277"
    canteens = {Canteen.MENSA_BILDUNGSCAMPUS_HEILBRONN}

    def parse(self, canteen: Canteen) -> Optional[Dict[datetime.date, Menu]]:
        menus: Dict[datetime.date, Menu] = {}

        for date_str in self.__get_available_dates():
            date_obj = datetime.date.fromisoformat(date_str)
            page_link = f"{self.base_url}/days/{date_str}/meals"
            try:
                page = requests.get(page_link, timeout=DEFAULT_TIMEOUT)
                page.raise_for_status()
                meals = page.json()
            except (requests.RequestException, ValueError) as exc:
                warn(f"Could not fetch Heilbronn meals for {date_str} from {page_link}: {exc}")
                continue
            dishes = [self.__parse_meal(element) for element in meals]
            menus[date_obj] = Menu(date_obj, dishes)
        return menus

    @staticmethod
    def __parse_meal(element: Dict[str, Any]) -> Dish:
        prices = element["prices"]
        return Dish(
            element["name"],
            Prices(
                Price(Price.euros_to_cents(prices["students"])),
                Price(Price.euros_to_cents(prices["employees"])),
                Price(Price.euros_to_cents(prices["others"])),
            ),
            set(),
            element["category"],
        )

    def __get_available_dates(self) -> List[str]:
        url = f"{self.base_url}/days"
        try:
            response = requests.get(url, timeout=DEFAULT_TIMEOUT)
            response.raise_for_status()
            days: List[Dict[str, Any]] = response.json()
        except (requests.RequestException, ValueError) as exc:
            warn(f"Could not fetch Heilbronn available dates from {url}: {exc}")
            return []
        return [element["date"] for element in days if not element["closed"]]
