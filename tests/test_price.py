import json
from datetime import date

import pytest
from lxml import html  # nosec: https://github.com/TUM-Dev/eat-api/issues/19
from pyopenmensa.feed import LazyBuilder

from eat_api import openmensa
from eat_api.entities import Canteen, Dish, Price, Prices
from eat_api.menu_parser import FMIBistroMenuParser, StudentenwerkMenuParser
from eat_api.utils import file_util


class TestPricePrecision:
    @pytest.mark.parametrize(
        ("cents", "expected_euros"),
        [
            (540, 5.4),
            (30, 0.3),
            (330, 3.3),
            (310, 3.1),
            (690, 6.9),
            (820, 8.2),
            (0, 0.0),
        ],
    )
    def test_price_stores_cents_and_computes_euro_property(self, cents: int, expected_euros: float) -> None:
        price = Price(cents)
        assert price.base_price_in_cents == cents
        assert isinstance(price.base_price_in_cents, int)
        assert price.base_price == expected_euros
        assert json.loads(json.dumps(price.to_json_obj())) == {
            "base_price_in_cents": cents,
            "price_per_unit_in_cents": None,
            "unit": None,
        }

    def test_price_properties_always_calculate_from_cents(self) -> None:
        price = Price(100, 90, "100g")
        assert price.base_price == 1.0
        assert price.price_per_unit == 0.9

        price.base_price_in_cents = 250
        price.price_per_unit_in_cents = 115
        assert price.base_price == 2.5
        assert price.price_per_unit == 1.15

        price.base_price_in_cents = None
        price.price_per_unit_in_cents = None
        assert price.base_price is None
        assert price.price_per_unit is None

    def test_price_per_unit_in_cents_serialization(self) -> None:
        price = Price(0, 30, "100g")
        assert price.base_price_in_cents == 0
        assert price.base_price == 0.0
        assert price.price_per_unit_in_cents == 30
        assert price.price_per_unit == 0.3
        assert price.to_json_obj() == {
            "base_price_in_cents": 0,
            "price_per_unit_in_cents": 30,
            "unit": "100g",
        }

    @pytest.mark.parametrize(
        ("raw_amount", "expected_cents"),
        [
            (4.6 + 0.8, 540),
            (0.1 + 0.2, 30),
            (1.1 + 2.2, 330),
            (2.3 + 0.8, 310),
            (6.1 + 0.8, 690),
            (7.4 + 0.8, 820),
            (None, None),
        ],
    )
    def test_euros_to_cents_normalizes_float_artifacts(
        self, raw_amount: float | None, expected_cents: int | None
    ) -> None:
        assert Price.euros_to_cents(raw_amount) == expected_cents

    def test_price_equality_and_hashing(self) -> None:
        from_sum = Price(460 + 80)
        from_literal = Price(540)
        from_euros = Price(Price.euros_to_cents(4.6 + 0.8))

        assert from_sum == from_literal == from_euros
        assert hash(from_sum) == hash(from_literal) == hash(from_euros)
        assert len({from_sum, from_literal, from_euros}) == 1

    def test_set_base_price_in_cents(self) -> None:
        prices = Prices(Price(100), Price(200), Price(300))
        prices.set_base_price_in_cents(540)

        assert prices.students is not None
        assert prices.staff is not None
        assert prices.guests is not None
        assert prices.students.base_price_in_cents == 540
        assert prices.staff.base_price_in_cents == 540
        assert prices.guests.base_price_in_cents == 540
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
    def test_parse_cents(self, price_str: str, expected_cents: int) -> None:
        cents = Price.parse_cents(price_str)
        assert cents == expected_cents
        assert Price(cents).base_price == expected_cents / 100

    def test_fmi_bistro_guest_surcharge_has_no_float_artifact(self) -> None:
        text = file_util.load_txt("tests/assets/fmi/for-generation/calendar_week_2023_21.txt")
        # 4.6 + 0.8 == 5.3999999999999995 in IEEE 754 binary floating point
        modified_text = text.replace("6,50 €", "4,60 €", 1)
        menus = FMIBistroMenuParser().get_menus(modified_text, 2023, 21)

        monday_dishes = menus[date(2023, 5, 22)].dishes
        matching = [dish for dish in monday_dishes if dish.prices.students == Price(460)]
        assert len(matching) == 1

        dish_prices = matching[0].prices
        assert dish_prices.students == Price(460)
        assert dish_prices.staff == Price(460)
        assert dish_prices.guests == Price(540)
        serialized = json.dumps(dish_prices.to_json_obj())
        assert "5.3999999999999995" not in serialized
        assert '"base_price_in_cents": 540' in serialized

    def test_openmensa_handles_cent_price(self) -> None:
        canteen = LazyBuilder()
        day = date(2023, 5, 22)
        dish = Dish("Testgericht", Prices(Price(540)), set(), "Tagesgericht")

        openmensa.addDishToCanteen(dish, day, canteen)
        meal = canteen._days[day]["Speiseplan"][0]
        assert meal[2] == {"other": 540}


class TestStudentenwerkPizzaPrices:
    @pytest.mark.parametrize("canteen", [Canteen.MENSA_WEIHENSTEPHAN, Canteen.MENSA_LOTHSTR])
    @pytest.mark.parametrize(
        ("dish_type", "meatless", "expected_prices"),
        [
            ("Pizza Veggie", "1", Prices(Price(450), Price(500), Price(600))),
            ("Pizza Wurst", "0", Prices(Price(500), Price(550), Price(650))),
            ("Pizza", "1", Prices(Price(450), Price(500), Price(600))),
            ("Pizza", "0", Prices(Price(500), Price(550), Price(650))),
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
