from pyopenmensa.feed import LazyBuilder


def openmensa(weeks, directory):
    canteen = weeksToCanteenFeed(weeks)

    writeFeedToFile(canteen, directory)


def weeksToCanteenFeed(weeks):
    canteen = LazyBuilder()  # canteen container
    # iterate through weeks
    for calendar_week in weeks:
        # get Week object
        week = weeks[calendar_week]
        # get year of calendar week
        days = week.days

        # iterate through days
        for menu in days:
            # iterate through dishes
            for dish in menu.dishes:
                addDishToCanteen(dish, menu.menu_date, canteen)

    return canteen


def addDishToCanteen(dish, date, canteen):
    if dish.prices.students is not None and dish.prices.students.base_price is not None:
        prices = {"other": dish.prices.students.base_price}
    else:
        prices = {}
    if dish.name:
        canteen.addMeal(date, "Speiseplan", dish.name, prices=prices)
    else:
        print("[WARNING] Empty dish name found: " + str(dish))


def writeFeedToFile(canteen, directory):
    with open(f"{str(directory)}/feed.xml", "w", encoding="utf-8") as outfile:
        outfile.write(canteen.toXMLFeed())
