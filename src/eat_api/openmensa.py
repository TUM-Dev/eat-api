from __future__ import annotations

import datetime
import logging
from pathlib import Path
from typing import Dict, Tuple

from pyopenmensa.feed import LazyBuilder

from eat_api.entities import Dish, Language, Week

logger = logging.getLogger(__name__)


def write_openmensa_feed(weeks: Dict[Tuple[int, int], Week], directory: str | Path) -> None:
    canteen = weeks_to_canteen_feed(weeks)
    write_feed_to_file(canteen, directory)


def weeks_to_canteen_feed(weeks: Dict[Tuple[int, int], Week]) -> LazyBuilder:
    canteen = LazyBuilder()
    for week in weeks.values():
        for menu in week.days:
            for dish in menu.dishes:
                add_dish_to_canteen(dish, menu.menu_date, canteen)
    return canteen


def add_dish_to_canteen(dish: Dish, date: datetime.date, canteen: LazyBuilder) -> None:
    if not dish.name:
        logger.warning("Empty dish name found: %s", dish)
        return

    prices: Dict[str, float] = {}
    if dish.prices.students is not None and dish.prices.students.base_price is not None:
        prices["student"] = dish.prices.students.base_price
    if dish.prices.staff is not None and dish.prices.staff.base_price is not None:
        prices["employee"] = dish.prices.staff.base_price
    if dish.prices.guests is not None and dish.prices.guests.base_price is not None:
        prices["other"] = dish.prices.guests.base_price

    notes = [label.text[Language.DE] for label in sorted(dish.labels)]
    category = dish.dish_type or "Speiseplan"
    canteen.addMeal(date, category, dish.name, notes=notes, prices=prices)


def write_feed_to_file(canteen: LazyBuilder, directory: str | Path) -> None:
    output_path = Path(directory) / "feed.xml"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(canteen.toXMLFeed(), encoding="utf-8")
