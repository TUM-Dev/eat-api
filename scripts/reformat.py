#!/bin/python3

import json
import os
import re
from datetime import datetime, timedelta


class Dish:
    def __init__(self, name, prices, labels, dish_type, date):
        self.name = name
        self.prices = prices
        self.labels = labels
        self.dish_type = self.uniformDishType(dish_type)
        self.date = date

    @staticmethod
    def uniformDishType(dish_type):
        if not dish_type:
            return "Tagesgericht"
        return re.sub(r"\s*\d+$", "", dish_type)


class Canteen:
    def __init__(self, node):
        self.canteen_id = node.get("canteen_id")
        self.dishes = []
        # Get the reference date (yesterday)
        refDate = datetime.today() - timedelta(days=1)
        for week in node.get("weeks"):
            for day in week.get("days"):
                date = day.get("date")
                if date:
                    date_parsed = datetime.strptime(date, "%Y-%m-%d")
                    # Only add dishes, their date is greater than yesterday
                    if date_parsed >= refDate:
                        for dish in day.get("dishes"):
                            self.dishes.append(
                                Dish(
                                    dish.get("name"),
                                    dish.get("prices"),
                                    dish.get("labels", ""),
                                    dish.get("dish_type"),
                                    date,
                                ),
                            )


def main():
    directory = os.environ.get("OUT_DIR", "dist")
    if os.path.isdir(directory):
        os.chdir(directory)

        canteens = []
        print('Loading "all.json"')
        # Read all menus from the "all.json" file
        if os.path.isfile("all.json"):
            with open("all.json", "r", encoding="utf-8") as input_file:
                data = json.load(input_file)
                print('Parsing "all.json"')
                for c in data.get("canteens"):
                    canteens.append(Canteen(c))

        print('Saving result to "all_ref.json"')
        with open("all_ref.json", "w", encoding="utf-8") as outfile:
            json.dump(canteens, outfile, default=lambda o: o.__dict__, separators=(",", ":"), ensure_ascii=False)
        print("Done")


if __name__ == "__main__":
    main()
