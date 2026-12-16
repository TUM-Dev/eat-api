import json
from datetime import date

import pytest
from lxml import html  # nosec: https://github.com/TUM-Dev/eat-api/issues/19
from pyopenmensa.feed import LazyBuilder

import openmensa
from entities import Canteen, Dish, Price, Prices
from menu_parser import FMIBistroMenuParser, StudentenwerkMenuParser
from utils import file_util


class TestPricePrecision:
    @pytest.mark.parametrize(
        ("raw_amount", "expected"),
        [
            (4.6 + 0.8, 5.4),
            (0.1 + 0.2, 0.3),
            (1.1 + 2.2, 3.3),
            (2.3 + 0.8, 3.1),
            (6.1 + 0.8, 6.9),
            (7.4 + 0.8, 8.2),
        ],
    )
    def test_price_normalizes_float_artifacts(self, raw_amount: float, expected: float) -> None:
        price = Price(raw_amount)
        assert price.base_price == expected
        assert json.loads(json.dumps(price.to_json_obj())) == {
            "base_price": expected,
            "price_per_unit": None,
            "unit": None,
        }
        assert str(expected) in json.dumps(price.to_json_obj())

    def test_price_per_unit_normalizes_float_artifacts(self) -> None:
        price = Price(0, 0.1 + 0.2, "100g")
        assert price.base_price == 0
        assert isinstance(price.base_price, int)
        assert price.price_per_unit == 0.3
        assert price.to_json_obj() == {"base_price": 0, "price_per_unit": 0.3, "unit": "100g"}

    def test_price_equality_and_hashing(self) -> None:
        from_float_sum = Price(4.6 + 0.8)
        from_literal = Price(5.4)
        from_cents = Price.from_cents(460 + 80)

        assert from_float_sum == from_literal == from_cents
        assert hash(from_float_sum) == hash(from_literal) == hash(from_cents)
        assert len({from_float_sum, from_literal, from_cents}) == 1

    def test_set_base_price_normalizes(self) -> None:
        prices = Prices(Price(1.0), Price(2.0), Price(3.0))
        prices.set_base_price(4.6 + 0.8)

        assert prices.students is not None
        assert prices.staff is not None
        assert prices.guests is not None
        assert prices.students.base_price == 5.4
        assert prices.staff.base_price == 5.4
        assert prices.guests.base_price == 5.4

    @pytest.mark.parametrize(
        ("price_str", "expected_cents"),
        [
            ("4,60", 460),
            ("4,6", 460),
            ("4,60 €", 460),
            ("4.60", 460),
            ("0,80", 80),
            ("5", 500),
            ("0", 0),
        ],
    )
    def test_parse_cents_and_from_cents(self, price_str: str, expected_cents: int) -> None:
        cents = Price.parse_cents(price_str)
        assert cents == expected_cents
        assert Price.from_cents(cents).base_price == expected_cents / 100

    def test_fmi_bistro_guest_surcharge_has_no_float_artifact(self) -> None:
        text = file_util.load_txt("src/test/assets/fmi/for-generation/calendar_week_2023_21.txt")
        # 4.6 + 0.8 == 5.3999999999999995 in IEEE 754 binary floating point
        modified_text = text.replace("6,50 €", "4,60 €", 1)
        menus = FMIBistroMenuParser().get_menus(modified_text, 2023, 21)

        monday_dishes = menus[date(2023, 5, 22)].dishes
        matching = [dish for dish in monday_dishes if dish.prices.students == Price(4.6)]
        assert len(matching) == 1

        dish_prices = matching[0].prices
        assert dish_prices.students == Price(4.6)
        assert dish_prices.staff == Price(4.6)
        assert dish_prices.guests == Price(5.4)
        serialized = json.dumps(dish_prices.to_json_obj())
        assert "5.3999999999999995" not in serialized
        assert '"base_price": 5.4' in serialized

    def test_openmensa_handles_normalized_price(self) -> None:
        canteen = LazyBuilder()
        day = date(2023, 5, 22)
        dish = Dish("Testgericht", Prices(Price(4.6 + 0.8)), set(), "Tagesgericht")

        openmensa.addDishToCanteen(dish, day, canteen)
        meal = canteen._days[day]["Speiseplan"][0]
        assert meal[2] == {"other": 540}


class TestStudentenwerkPizzaPrices:
    @pytest.mark.parametrize("canteen", [Canteen.MENSA_WEIHENSTEPHAN, Canteen.MENSA_LOTHSTR])
    @pytest.mark.parametrize(
        ("dish_type", "meatless", "expected_prices"),
        [
            ("Pizza Veggie", "1", Prices(Price(4.50), Price(5.00), Price(6.00))),
            ("Pizza Wurst", "0", Prices(Price(5.00), Price(5.50), Price(6.50))),
            ("Pizza", "1", Prices(Price(4.50), Price(5.00), Price(6.00))),
            ("Pizza", "0", Prices(Price(5.00), Price(5.50), Price(6.50))),
        ],
    )
    def test_weihenstephan_and_lothstr_pizza_prices(
        self,
        canteen: Canteen,
        dish_type: str,
        meatless: str,
        expected_prices: Prices,
    ) -> None:
        page_html = html.fromstring(
            f"""
            <div class="c-schedule__item">
              <div class="c-schedule__header"><strong>17.12.2026</strong></div>
              <ul>
                <li class="c-menu-dish-list__item"
                    data-essen-zusatz=""
                    data-essen-allergene="Gl,Mi"
                    data-essen-typ=""
                    data-essen-fleischlos="{meatless}">
                  <span class="stwm-artname">{dish_type}</span>
                  <p class="c-menu-dish__title">Test Pizza</p>
                </li>
              </ul>
            </div>
            """,
        )
        menu = StudentenwerkMenuParser().get_menu(page_html, canteen)
        assert menu is not None
        assert len(menu.dishes) == 1
        assert menu.dishes[0].prices == expected_prices
