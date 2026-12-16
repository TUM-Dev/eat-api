from datetime import date

from pyopenmensa.feed import LazyBuilder

from eat_api import openmensa
from eat_api.entities import Dish, Label, Menu, Price, Prices, Week


def test_should_add_dish_to_canteen():
    canteen = LazyBuilder()
    dateobj = date(2017, 3, 27)
    dish = Dish(
        "Gulasch vom Schwein",
        Prices(Price(190), Price(250), Price(310)),
        {Label.PORK, Label.GLUTEN},
        "Tagesgericht",
    )

    openmensa.add_dish_to_canteen(dish, dateobj, canteen)
    meal = canteen._days[dateobj]["Tagesgericht"][0]
    assert meal[0] == "Gulasch vom Schwein"
    assert meal[1] == ["Gluten", "Schweinefleisch"]
    assert meal[2] == {"student": 190, "employee": 250, "other": 310}


def test_should_handle_dish_without_prices():
    canteen = LazyBuilder()
    dateobj = date(2017, 3, 27)
    dish = Dish("Tagessuppe", Prices(), set(), "")

    openmensa.add_dish_to_canteen(dish, dateobj, canteen)
    meal = canteen._days[dateobj]["Speiseplan"][0]
    assert meal == ("Tagessuppe", [], {})


def test_should_add_week_to_canteen():
    date_mon = date(2017, 11, 6)
    date_wed = date(2017, 11, 8)
    dish_aktion = Dish(
        "Pochiertes Lachsfilet mit Dillsoße dazu Minze-Reis",
        Prices(Price(650)),
        {Label.CELERY, Label.MILK},
        "Tagesgericht",
    )
    dish_pasta = Dish("Spaghetti al Pomodoro", Prices(Price(360)), {Label.GLUTEN}, "Pasta")
    weeks = Week.to_weeks(
        {
            date_mon: Menu(date_mon, [dish_aktion]),
            date_wed: Menu(date_wed, [dish_aktion, dish_pasta]),
        }
    )

    canteen = openmensa.weeks_to_canteen_feed(weeks)
    assert canteen.hasMealsFor(date_mon) is True
    assert canteen.hasMealsFor(date_wed) is True
    assert canteen._days[date_wed]["Tagesgericht"][0][0] == "Pochiertes Lachsfilet mit Dillsoße dazu Minze-Reis"
    assert canteen._days[date_wed]["Pasta"][0][0] == "Spaghetti al Pomodoro"
