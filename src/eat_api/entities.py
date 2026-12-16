# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple


@dataclass(frozen=True)
class Price:
    base_price_in_cents: Optional[int] = None
    price_per_unit_in_cents: Optional[int] = None
    unit: Optional[str] = None

    @property
    def base_price(self) -> Optional[float]:
        return self.base_price_in_cents / 100 if self.base_price_in_cents is not None else None

    @property
    def price_per_unit(self) -> Optional[float]:
        return self.price_per_unit_in_cents / 100 if self.price_per_unit_in_cents is not None else None

    @staticmethod
    def euros_to_cents(value: Optional[float]) -> Optional[int]:
        if value is None:
            return None
        return int((Decimal(str(value)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    @staticmethod
    def parse_cents(price_str: str) -> int:
        normalized = price_str.replace("€", "").replace(",", ".").strip()
        return int((Decimal(normalized) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    def __repr__(self) -> str:
        if self.price_per_unit and self.unit:
            if self.base_price is not None:
                return f"{self.base_price: .2f}€ + {self.price_per_unit: .2f} {self.unit}"
            return f"{self.base_price} + {self.price_per_unit} {self.unit}"
        if self.base_price is not None:
            return f"{self.base_price: .2f}€"
        return f"{self.base_price}"

    def to_json_obj(self) -> Dict[str, Any]:
        return {
            "base_price_in_cents": self.base_price_in_cents,
            "price_per_unit_in_cents": self.price_per_unit_in_cents,
            "unit": self.unit,
        }


@dataclass(frozen=True)
class Prices:
    students: Optional[Price] = None
    staff: Optional[Price] = None
    guests: Optional[Price] = None

    def __post_init__(self) -> None:
        # Fall back to the students price if there is only one price available.
        # Safe because Price is frozen/immutable.
        if self.staff is None:
            object.__setattr__(self, "staff", self.students)
        if self.guests is None:
            object.__setattr__(self, "guests", self.students)

    def __repr__(self) -> str:
        return f"students: {self.students}, staff: {self.staff}, guests: {self.guests}"

    def to_json_obj(self) -> Dict[str, Any]:
        return {
            "students": self.students.to_json_obj() if self.students is not None else None,
            "staff": self.staff.to_json_obj() if self.staff is not None else None,
            "guests": self.guests.to_json_obj() if self.guests is not None else None,
        }


@dataclass(frozen=True)
class Location:
    address: str
    latitude: float
    longitude: float

    def to_json_obj(self) -> Dict[str, Any]:
        return {
            "address": self.address,
            "latitude": self.latitude,
            "longitude": self.longitude,
        }


@dataclass(frozen=True)
class OpenHours:
    mon: Optional[Tuple[str, str]] = None
    tue: Optional[Tuple[str, str]] = None
    wed: Optional[Tuple[str, str]] = None
    thu: Optional[Tuple[str, str]] = None
    fri: Optional[Tuple[str, str]] = None
    sat: Optional[Tuple[str, str]] = None
    sun: Optional[Tuple[str, str]] = None

    @classmethod
    def weekdays(
        cls,
        start: str,
        end: str,
        *,
        fri_end: Optional[str] = None,
    ) -> OpenHours:
        day = (start, end)
        fri = (start, fri_end) if fri_end is not None else day
        return cls(mon=day, tue=day, wed=day, thu=day, fri=fri)

    @staticmethod
    def day_to_obj(day: Optional[Tuple[str, str]]) -> Optional[Dict[str, str]]:
        if day:
            return {"start": day[0], "end": day[1]}
        return None

    def to_json_obj(self) -> Dict[str, Optional[Dict[str, str]]]:
        return {
            "mon": self.day_to_obj(self.mon),
            "tue": self.day_to_obj(self.tue),
            "wed": self.day_to_obj(self.wed),
            "thu": self.day_to_obj(self.thu),
            "fri": self.day_to_obj(self.fri),
            "sat": self.day_to_obj(self.sat),
            "sun": self.day_to_obj(self.sun),
        }


@dataclass(frozen=True)
class CanteenInfo:
    long_name: str
    location: Location
    open_hours: OpenHours
    url_id: Optional[int] = None
    queue_status: Optional[str] = None


class Canteen(Enum):
    def __init__(self, info: CanteenInfo) -> None:
        self.long_name = info.long_name
        self.site = info.location
        self.url_id = info.url_id
        self.canteen_id = self.name.lower().replace("_", "-")
        self.queue_status = info.queue_status
        self.open_hours = info.open_hours

    MENSA_ARCISSTR = CanteenInfo(
        long_name="Mensa Arcisstraße",
        location=Location("Arcisstraße 17, München", 48.14742, 11.56722),
        url_id=421,
        open_hours=OpenHours.weekdays("11:00", "14:00"),
    )
    MENSA_GARCHING = CanteenInfo(
        long_name="Mensa Garching",
        location=Location("Boltzmannstraße 19, Garching", 48.268132, 11.672263),
        url_id=422,
        queue_status="https://mensa.liste.party/api/",
        open_hours=OpenHours.weekdays("10:45", "14:15"),
    )
    MENSA_LEOPOLDSTR = CanteenInfo(
        long_name="Mensa Leopoldstraße",
        location=Location("Leopoldstraße 13a, München", 48.156311, 11.582446),
        url_id=411,
        open_hours=OpenHours.weekdays("11:00", "14:30", fri_end="14:00"),
    )
    MENSA_LOTHSTR = CanteenInfo(
        long_name="Mensa Lothstraße",
        location=Location("Lothstraße 13d, München", 48.153989, 11.552424),
        url_id=431,
        queue_status="https://api.redcube.dev/v1/capacity/MENSA_LOTHSTR",
        open_hours=OpenHours.weekdays("11:00", "14:00"),
    )
    MENSA_MARTINSRIED = CanteenInfo(
        long_name="Mensa Martinsried",
        location=Location("Großhaderner Straße 44, Planegg-Martinsried", 48.109824, 11.460006),
        url_id=412,
        open_hours=OpenHours.weekdays("11:00", "14:00"),
    )
    MENSA_PASING = CanteenInfo(
        long_name="Mensa Pasing",
        location=Location("Am Stadtpark 20, München", 48.141568, 11.451119),
        url_id=432,
        queue_status="https://api.redcube.dev/v1/capacity/MENSA_PASING",
        open_hours=OpenHours.weekdays("11:00", "14:00"),
    )
    MENSA_OTTOBRUNN = CanteenInfo(
        long_name="Mensa Ottobrunn-Taufkirchen",
        location=Location("Willy-Messerschmitt-Straße 5, 82024 Taufkirchen", 48.048873, 11.656094),
        url_id=433,
        open_hours=OpenHours.weekdays("11:00", "15:00"),
    )
    MENSA_WEIHENSTEPHAN = CanteenInfo(
        long_name="Mensa Weihenstephan",
        location=Location("Maximus-von-Imhof-Forum 5, Freising", 48.39959, 11.723147),
        url_id=423,
        open_hours=OpenHours.weekdays("11:00", "13:30"),
    )
    STUBISTRO_ARCISSTR = CanteenInfo(
        long_name="StuBistro Arcisstraße",
        location=Location("Arcisstraße 12, 80333 München", 48.146008, 11.567606),
        url_id=450,
        open_hours=OpenHours.weekdays("09:00", "15:00"),
    )
    STUBISTRO_GOETHESTR = CanteenInfo(
        long_name="StuBistro Goethestraße",
        location=Location("Goethestraße 70, München", 48.131396, 11.558264),
        url_id=418,
        open_hours=OpenHours.weekdays("11:00", "14:00"),
    )
    STUBISTRO_BUTENANDSTR = CanteenInfo(
        long_name="StuBistro Butenandtstraße",
        location=Location("Butenandtstraße 13, Gebäude F, München", 48.113744, 11.467514),
        url_id=414,
        open_hours=OpenHours.weekdays("09:00", "15:00", fri_end="14:30"),
    )
    STUBISTRO_ROSENHEIM = CanteenInfo(
        long_name="StuBistro Rosenheim",
        location=Location("Hochschulstraße 1, Rosenheim", 47.867344, 12.107559),
        url_id=441,
        open_hours=OpenHours.weekdays("09:00", "15:30", fri_end="14:00"),
    )
    STUBISTRO_SCHELLINGSTR = CanteenInfo(
        long_name="StuBistro Schellingstraße",
        location=Location("Schellingstraße 3, München", 48.148893, 11.579027),
        url_id=416,
        open_hours=OpenHours.weekdays("09:00", "16:30", fri_end="14:30"),
    )
    STUBISTRO_MARTINSRIED = CanteenInfo(
        long_name="StuBistro Martinsried",
        location=Location("Großhadernerstr. 9a, 82152 Planegg-Martinsried", 48.109994, 11.458461),
        url_id=415,
        open_hours=OpenHours.weekdays("08:30", "14:30"),
    )
    STUCAFE_ADALBERTSTR = CanteenInfo(
        long_name="StuCafé Adalbertstraße",
        location=Location("Adalbertstraße 5, München", 48.151374, 11.580448),
        url_id=452,
        open_hours=OpenHours.weekdays("11:00", "14:00"),
    )
    STUCAFE_AKADEMIE_WEIHENSTEPHAN = CanteenInfo(
        long_name="StuCafé Akademie Weihenstephan",
        location=Location("Alte Akademie 1, Freising", 48.3948, 11.729338),
        url_id=456,
        open_hours=OpenHours.weekdays("08:00", "14:30", fri_end="14:00"),
    )
    STUCAFE_ARCISSTR = CanteenInfo(
        long_name="StuCafé Arcisstraße (Audimax)",
        location=Location("Arcisstraße 21, 80333 München", 48.149513, 11.567171),
        url_id=522,
        open_hours=OpenHours.weekdays("08:00", "16:00", fri_end="15:00"),
    )
    STUCAFE_WEIHENSTEPHAN_MAXIMUS = CanteenInfo(
        long_name="StuCafé Weihenstephan-Maximus",
        location=Location("Maximus-von-Imhof-Forum 5, 85354 Freising", 48.399751, 11.723394),
        url_id=454,
        open_hours=OpenHours.weekdays("08:30", "15:00", fri_end="14:00"),
    )
    STUCAFE_BOLTZMANNSTR = CanteenInfo(
        long_name="StuBistro Boltzmannstraße",
        location=Location("Boltzmannstraße 15, Garching", 48.265768, 11.667593),
        url_id=457,
        open_hours=OpenHours.weekdays("08:30", "16:30", fri_end="15:00"),
    )
    STUCAFE_CONNOLLYSTR = CanteenInfo(
        long_name="StuCafé Connollystraße",
        location=Location("Connollystraße 32, München", 48.180179, 11.544467),
        url_id=425,
        open_hours=OpenHours.weekdays("09:00", "15:00", fri_end="14:00"),
    )
    STUCAFE_GARCHING = CanteenInfo(
        long_name="StuBistro Garching",
        location=Location("Boltzmannstraße 19, Garching", 48.268268, 11.6717),
        url_id=426,
        open_hours=OpenHours.weekdays("09:00", "16:00", fri_end="15:00"),
    )
    STUCAFE_KARLSTR = CanteenInfo(
        long_name="StuCafé Karlstraße",
        location=Location("Karlstraße 6, München", 48.142759, 11.568432),
        url_id=532,
        open_hours=OpenHours.weekdays("08:15", "15:00"),
    )
    STUCAFE_PASING = CanteenInfo(
        long_name="StuCafé Pasing",
        location=Location("Am Stadtpark 20, München", 48.141568, 11.451119),
        url_id=534,
        queue_status="https://api.redcube.dev/v1/capacity/STUCAFE_PASING",
        open_hours=OpenHours(
            mon=("07:45", "16:15"),
            tue=("07:45", "16:15"),
            wed=("07:45", "16:00"),
            thu=("07:45", "16:00"),
            fri=("07:45", "14:30"),
        ),
    )
    FMI_BISTRO = CanteenInfo(
        long_name="FMI Bistro Garching",
        location=Location("Boltzmannstraße 3, 85748 Garching", 48.262408, 11.668028),
        open_hours=OpenHours.weekdays("11:00", "14:00"),
    )
    MEDIZINER_MENSA = CanteenInfo(
        long_name="Mediziner Mensa",
        location=Location("Ismaninger Straße 22, 81675 München", 48.136569, 11.5993226),
        open_hours=OpenHours.weekdays("08:00", "15:30"),
    )
    MENSA_STRAUBING = CanteenInfo(
        long_name="Mensa Straubing",
        location=Location("Schulgasse 22, 94315 Straubing", 48.8845587, 12.5829364),
        open_hours=OpenHours.weekdays("07:30", "15:00", fri_end="14:30"),
    )
    MENSA_BILDUNGSCAMPUS_HEILBRONN = CanteenInfo(
        long_name="Mensa Bildungscampus Heilbronn",
        location=Location("Bildungscampus 8, 74076 Heilbronn", 49.14863559683538, 9.21598792582061),
        open_hours=OpenHours.weekdays("11:00", "14:30"),
    )

    @staticmethod
    def get_canteen_by_str(canteen_str: str) -> Canteen:
        return Canteen[canteen_str.upper().replace("-", "_")]

    def to_json_obj(self) -> Dict[str, object]:
        return {
            "id": self.canteen_id,
            "name": self.long_name,
            "location": self.site.to_json_obj(),
            "queue_status": self.queue_status,
            "open_hours": self.open_hours.to_json_obj(),
        }


class Language(Enum):
    def __init__(self, base_url: str, label: str, flag: str) -> None:
        self.base_url = base_url
        self.label = label
        self.flag = flag

    DE = "de/", "Deutsch", "🇩🇪"
    EN = "en/", "English", "🇬🇧"

    def to_json_obj(self) -> Dict[str, object]:
        return {
            "id": self.name,
            "base_url": self.base_url,
            "name": self.label,
            "flag": self.flag,
        }


class Label(Enum):
    def __init__(self, text: Dict[Language, str], abbreviation: str) -> None:
        self.text = text
        self.abbreviation = abbreviation

    GLUTEN = {Language.DE: "Gluten", Language.EN: "gluten-containing cereals"}, "🌿"
    WHEAT = {Language.DE: "Weizen", Language.EN: "wheat"}, "GlW"
    RYE = {Language.DE: "Roggen", Language.EN: "rye"}, "GlR"
    BARLEY = {Language.DE: "Gerste", Language.EN: "barley"}, "GlG"
    OAT = {Language.DE: "Hafer", Language.EN: "oat"}, "GlH"
    SPELT = {Language.DE: "Dinkel", Language.EN: "spelt"}, "GlD"
    HYBRIDS = {Language.DE: "Hybridstämme", Language.EN: "hybrid strains"}, "GlHy"
    SHELLFISH = {Language.DE: "Krebstiere", Language.EN: "shellfish"}, "🦀"
    CHICKEN_EGGS = {Language.DE: "Eier", Language.EN: "egg"}, "🥚"
    FISH = {Language.DE: "Fisch", Language.EN: "fish"}, "🐟"
    PEANUTS = {Language.DE: "Erdnüsse", Language.EN: "peanut"}, "🥜"
    SOY = {Language.DE: "Soja", Language.EN: "soy"}, "So"
    MILK = {Language.DE: "Milch", Language.EN: "milk"}, "🥛"
    LACTOSE = {Language.DE: "Laktose", Language.EN: "lactose"}, "La"
    ALMONDS = {Language.DE: "Mandeln", Language.EN: "almonds"}, "ScM"
    HAZELNUTS = {Language.DE: "Haselnüsse", Language.EN: "hazelnuts"}, "🌰"
    WALNUTS = {Language.DE: "Walnüsse", Language.EN: "walnuts"}, "ScW"
    CASHEWS = {Language.DE: "Cashewnüsse", Language.EN: "cashews"}, "ScC"
    PECAN = {Language.DE: "Pekannüsse", Language.EN: "pecans"}, "ScPe"
    PISTACHIOS = {Language.DE: "Pistazien", Language.EN: "pistachios"}, "ScPi"
    MACADAMIA = {Language.DE: "Macadamianüsse", Language.EN: "macadamias"}, "ScMa"
    CELERY = {Language.DE: "Sellerie", Language.EN: "celery"}, "Sl"
    MUSTARD = {Language.DE: "Senf", Language.EN: "mustard"}, "Sf"
    SESAME = {Language.DE: "Sesam", Language.EN: "sesame"}, "Se"
    SULPHURS = {Language.DE: "Schwefeldioxid", Language.EN: "sulphurs"}, "🔻"
    SULFITES = {Language.DE: "Sulfite", Language.EN: "sulfites"}, "🔺"
    LUPIN = {Language.DE: "Lupine", Language.EN: "lupin"}, "Lu"
    MOLLUSCS = {Language.DE: "Weichtiere", Language.EN: "molluscs"}, "🐙"
    SHELL_FRUITS = {Language.DE: "Schalenfrüchte", Language.EN: "shell fruits"}, "🥥"

    BAVARIA = {Language.DE: "Zertifizierte Qualität Bayern", Language.EN: "Certified quality Bavaria"}, "GQB"
    MSC = {Language.DE: "Marine Stewardship Council", Language.EN: "Marine Stewardship Council"}, "🎣"
    DYESTUFF = {Language.DE: "Farbstoffe", Language.EN: "dyestuff"}, "🎨"
    PRESERVATIVES = {Language.DE: "Konservierungsstoffe", Language.EN: "preservatives"}, "🥫"
    ANTIOXIDANTS = {Language.DE: "Antioxidantien", Language.EN: "antioxidants"}, "⚗"
    FLAVOR_ENHANCER = {Language.DE: "Geschmacksverstärker", Language.EN: "flavor enhancer"}, "🔬"
    WAXED = {Language.DE: "Gewachst", Language.EN: "waxed"}, "🐝"
    PHOSPHATES = {Language.DE: "Phosphate", Language.EN: "phosphates"}, "🔷"
    SWEETENERS = {Language.DE: "Süßungsmittel", Language.EN: "sweeteners"}, "🍬"
    PHENYLALANINE = {Language.DE: "Phenylalanin", Language.EN: "with a source of phenylalanine"}, "💊"
    COCOA_CONTAINING_GREASE = {Language.DE: "Kakaohaltiges Fett", Language.EN: "cocoa-containing grease"}, "🍫"
    GELATIN = {Language.DE: "Gelatine", Language.EN: "gelatin"}, "🍮"
    ALCOHOL = {Language.DE: "Alkohol", Language.EN: "alcohol"}, "🍷"
    PORK = {Language.DE: "Schweinefleisch", Language.EN: "pork"}, "🐖"
    BEEF = {Language.DE: "Rinderfleisch", Language.EN: "beef"}, "🐄"
    VEAL = {Language.DE: "Kalbsfleisch", Language.EN: "veal"}, "🐂"
    WILD_MEAT = {Language.DE: "Wildfleisch", Language.EN: "wild meat"}, "🐗"
    LAMB = {Language.DE: "Lammfleisch", Language.EN: "lamb"}, "🐑"
    GARLIC = {Language.DE: "Knoblauch", Language.EN: "garlic"}, "🧄"
    POULTRY = {Language.DE: "Geflügel", Language.EN: "poultry"}, "🐔"
    CEREAL = {Language.DE: "Getreide", Language.EN: "cereal"}, "🌾"
    MEAT = {Language.DE: "Fleisch", Language.EN: "meat"}, "🍖"
    VEGAN = {Language.DE: "Vegan", Language.EN: "vegan"}, "🫑"
    VEGETARIAN = {Language.DE: "Vegetarisch", Language.EN: "vegetarian"}, "🥕"

    def __lt__(self, other: object) -> bool:
        if self.__class__ is other.__class__:
            return self.name < other.name
        return NotImplemented

    @staticmethod
    def add_supertype_labels(labels: Set[Label]) -> None:
        # insert supertypes
        if labels & {
            Label.ALMONDS,
            Label.HAZELNUTS,
            Label.MACADAMIA,
            Label.CASHEWS,
            Label.PECAN,
            Label.PISTACHIOS,
            Label.WALNUTS,
        }:
            labels |= {Label.SHELL_FRUITS}
        if labels & {
            Label.BARLEY,
            Label.HYBRIDS,
            Label.OAT,
            Label.RYE,
            Label.SPELT,
            Label.WHEAT,
        }:
            labels |= {Label.CEREAL}
        if labels & {Label.VEGAN}:
            labels |= {Label.VEGETARIAN}

        if labels & {
            Label.PORK,
            Label.BEEF,
            Label.VEAL,
            Label.WILD_MEAT,
            Label.LAMB,
            Label.POULTRY,
        }:
            labels |= {Label.MEAT}

    def to_json_obj(self) -> Dict[str, object]:
        return {
            "id": self.name,
            "text": {lang.name: text for lang, text in self.text.items()},
            "abbreviation": self.abbreviation,
        }


@dataclass(frozen=True)
class Dish:
    name: str
    prices: Prices
    labels: frozenset[Label]
    dish_type: str

    def __init__(
        self,
        name: str,
        prices: Prices,
        labels: Iterable[Label],
        dish_type: str,
    ) -> None:
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "prices", prices)
        object.__setattr__(self, "labels", frozenset(labels))
        object.__setattr__(self, "dish_type", dish_type)

    def __repr__(self) -> str:
        return f"{self.name} {str(sorted(self.labels))}: {str(self.prices)}"

    def to_json_obj(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "prices": self.prices.to_json_obj(),
            "labels": sorted(label.name for label in self.labels),
            "dish_type": self.dish_type,
        }


@dataclass
class Menu:
    menu_date: datetime.date
    dishes: List[Dish]

    __hash__ = None  # type: ignore[assignment]

    def __repr__(self) -> str:
        return f"{self.menu_date}: {self.dishes}"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, self.__class__):
            return self.menu_date == other.menu_date and set(self.dishes) == set(other.dishes)
        return False

    def remove_duplicates(self) -> None:
        self.dishes = list(dict.fromkeys(self.dishes))

    def to_json_obj(self) -> Dict[str, Any]:
        return {
            "date": str(self.menu_date),
            "dishes": [dish.to_json_obj() for dish in self.dishes],
        }


@dataclass
class Week:
    calendar_week: int
    year: int
    days: List[Menu]

    def __repr__(self) -> str:
        week_str = f"Week {self.year}-{self.calendar_week}"
        for day in self.days:
            week_str += f"\n {day}"
        return week_str

    def to_json_obj(self) -> Dict[str, Any]:
        return {
            "number": self.calendar_week,
            "year": self.year,
            "days": [menu.to_json_obj() for menu in self.days],
        }

    @staticmethod
    def to_weeks(menus: Dict[datetime.date, Menu]) -> Dict[Tuple[int, int], Week]:
        """Group menus by ISO year and week, which can span two calendar years."""
        weeks: Dict[Tuple[int, int], Week] = {}
        for menu in menus.values():
            year, number, _ = menu.menu_date.isocalendar()
            key = (year, number)
            if key not in weeks:
                weeks[key] = Week(number, year, [])
            weeks[key].days.append(menu)
        return weeks

    @staticmethod
    def get_non_weekend_days_for_calendar_week(year: int, calendar_week: int) -> List[datetime.date]:
        start_date = datetime.date.fromisocalendar(year, calendar_week, 1)
        return [start_date + datetime.timedelta(days=offset) for offset in range(5)]
