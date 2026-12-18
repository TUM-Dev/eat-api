import datetime
import logging
from pathlib import Path

from pyopenmensa.feed import LazyBuilder

from eat_api.entities import Dish, Language, Week

logger = logging.getLogger(__name__)


def write_openmensa_feed(weeks: dict[tuple[int, int], Week], directory: str | Path) -> None:
    canteen = weeks_to_canteen_feed(weeks)
    write_feed_to_file(canteen, directory)


def weeks_to_canteen_feed(weeks: dict[tuple[int, int], Week]) -> LazyBuilder:
    canteen = LazyBuilder()  # canteen container
    # iterate through weeks
    for week in weeks.values():
        # iterate through days
        for menu in week.days:
            # iterate through dishes
            for dish in menu.dishes:
                add_dish_to_canteen(dish, menu.menu_date, canteen)
    return canteen


def add_dish_to_canteen(dish: Dish, date: datetime.date, canteen: LazyBuilder) -> None:
    if not dish.name:
        logger.warning("Empty dish name found: %s", dish)
        return

    role_prices = (
        ("student", dish.prices.students),
        ("employee", dish.prices.staff),
        ("other", dish.prices.guests),
    )
    prices = {
        role: price.base_price for role, price in role_prices if price is not None and price.base_price is not None
    }
    notes = [label.text[Language.DE] for label in sorted(dish.labels)]
    canteen.addMeal(date, dish.dish_type or "Speiseplan", dish.name, notes=notes, prices=prices)


def write_feed_to_file(canteen: LazyBuilder, directory: str | Path) -> None:
    output_path = Path(directory) / "feed.xml"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(canteen.toXMLFeed(), encoding="utf-8")
