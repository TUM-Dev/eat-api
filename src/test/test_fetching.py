"""Regression coverage for current menu sources; all network responses are mocked."""

import datetime
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests
from lxml import html

from entities import Canteen, Label
from main import get_menu_parsing_strategy
from menu_parser import StudentenwerkMenuParser

ASSETS = Path(__file__).parent / "assets" / "studentenwerk" / "current"
CANTEENS = [
    (Canteen.MENSA_MARTINSRIED, 412, 11, "Pasta mit mediterraner Tomatensauce"),
    (Canteen.MENSA_PASING, 432, 6, "Schweizer Knöpflepfanne mit feinem Gemüse und Käse"),
    (Canteen.STUCAFE_ADALBERTSTR, 452, 4, "Pasta mit Gemüsebolognese"),
    (Canteen.STUCAFE_AKADEMIE_WEIHENSTEPHAN, 456, 2, "Pasta mit Gemüsebolognese"),
    (
        Canteen.STUCAFE_WEIHENSTEPHAN_MAXIMUS,
        454,
        2,
        "Burger mit Schinken und Käse überbacken, mit hausgemachter Burgersauce",
    ),
    (Canteen.MENSA_OTTOBRUNN, 433, 11, "Schweizer Knöpflepfanne mit feinem Gemüse und Käse"),
]


def response(content, url="https://example.org/"):
    return Mock(content=content, url=url, raise_for_status=Mock())


@pytest.mark.parametrize("canteen,url_id,dish_count,first_dish", CANTEENS)
def test_current_studentenwerk_sources(canteen, url_id, dish_count, first_dish):
    parser = get_menu_parsing_strategy(canteen)
    assert isinstance(parser, StudentenwerkMenuParser)
    assert canteen.url_id == url_id
    content = (ASSETS / f"{canteen.canteen_id}.html").read_bytes()
    with patch("menu_parser.requests.get", return_value=response(content)) as get:
        menus = parser.parse(canteen)
    get.assert_called_once_with(
        f"https://www.studierendenwerk-muenchen-oberbayern.de/gastronomie/speiseplan/speiseplan_{url_id}_-de.html",
        timeout=10.0,
    )
    assert list(menus) == [datetime.date(2026, 11, 4)]
    dishes = menus[datetime.date(2026, 11, 4)].dishes
    assert len(dishes) == dish_count
    assert dishes[0].name == first_dish
    assert Label.GLUTEN in dishes[0].labels


def test_stucafe_arcisstr_source():
    canteen = Canteen.STUCAFE_ARCISSTR
    parser = get_menu_parsing_strategy(canteen)
    assert isinstance(parser, StudentenwerkMenuParser)
    assert canteen.url_id == 522
    content = (ASSETS / "stucafe-arcisstr.html").read_bytes()
    with patch("menu_parser.requests.get", return_value=response(content)) as get:
        menus = parser.parse(canteen)
    get.assert_called_once_with(
        "https://www.studierendenwerk-muenchen-oberbayern.de/gastronomie/speiseplan/speiseplan_522_-de.html",
        timeout=10.0,
    )
    assert list(menus) == [datetime.date(2026, 12, 16)]
    dishes = menus[datetime.date(2026, 12, 16)].dishes
    assert len(dishes) == 3
    assert dishes[0].name == "Kichererbsencurry mit Gemüse und Chili"
    assert dishes[0].dish_type == "Wok"
    assert Label.VEGAN in dishes[0].labels
    assert dishes[1].name == "Crunchy Chicken Burger mit Gouda"
    assert dishes[1].dish_type == "Burger"
    assert Label.MEAT in dishes[1].labels


@pytest.mark.parametrize(
    "markers,expected",
    [
        ("Sc", {Label.SHELL_FRUITS}),
        ("Kr", {Label.SHELLFISH}),
        ("Sc,ScM", {Label.SHELL_FRUITS, Label.ALMONDS}),
        ("Sc,Kr", {Label.SHELL_FRUITS, Label.SHELLFISH}),
    ],
)
def test_studentenwerk_distinguishes_tree_nuts_and_shellfish(markers, expected):
    assert StudentenwerkMenuParser._parse_label(markers) == expected


def test_dishes_keep_their_own_labels_with_missing_attributes_and_nested_titles():
    tree = html.fromstring(
        """<div class="c-schedule__item extra">
        <div class="extra c-schedule__header"><strong>04.11.2026</strong></div><ul>
        <li class="extra c-menu-dish-list__item" data-essen-fleischlos="2">
          <span class="stwm-artname extra">Pasta</span>
          <p class="extra c-menu-dish__title"> Pasta <b>mit Tomaten</b> </p></li>
        <li class="c-menu-dish-list__item" data-essen-allergene="Mi" data-essen-fleischlos="1">
          <span class="stwm-artname"> </span><p class="c-menu-dish__title">Käsenudeln</p></li>
        <li class="c-menu-dish-list__item" data-essen-allergene="Fi" data-essen-fleischlos="0">
          <span class="stwm-artname">Fisch</span><p class="c-menu-dish__title">Fisch</p></li>
        </ul></div>""",
    )
    menu = StudentenwerkMenuParser().get_menu(tree, Canteen.MENSA_PASING)
    assert [dish.name for dish in menu.dishes] == ["Pasta mit Tomaten", "Käsenudeln", "Fisch"]
    assert [dish.dish_type for dish in menu.dishes] == ["Pasta", "Pasta", "Fisch"]
    assert Label.VEGAN in menu.dishes[0].labels
    assert Label.MILK not in menu.dishes[0].labels
    assert Label.MILK in menu.dishes[1].labels
    assert Label.FISH in menu.dishes[2].labels
    assert Label.MEAT not in menu.dishes[2].labels


def test_parsing_keeps_days_after_invalid_date_without_mixing_days():
    first = (ASSETS / "stucafe-akademie-weihenstephan.html").read_text()
    last = first.replace("04.11.2026", "05.11.2026").replace("Pasta mit Gemüsebolognese", "Andere Pasta")
    broken = '<div class="extra c-schedule__item"><div class="c-schedule__header"><strong>closed</strong></div></div>'
    content = f"<html><body>{first}{broken}{last}</body></html>".encode()
    with (
        patch("menu_parser.requests.get", return_value=response(content)),
        pytest.warns(UserWarning, match="Problematic date: closed"),
    ):
        menus = StudentenwerkMenuParser().parse(Canteen.STUCAFE_AKADEMIE_WEIHENSTEPHAN)
    assert list(menus) == [datetime.date(2026, 11, 4), datetime.date(2026, 11, 5)]
    assert menus[datetime.date(2026, 11, 4)].dishes[0].name == "Pasta mit Gemüsebolognese"
    assert menus[datetime.date(2026, 11, 5)].dishes[0].name == "Andere Pasta"


def test_missing_date_is_skipped():
    with pytest.warns(UserWarning, match="Missing date"):
        assert StudentenwerkMenuParser().get_menu(html.fromstring("<div/>"), Canteen.MENSA_PASING) is None


def test_studentenwerk_timeout_is_reported():
    with (
        patch("menu_parser.requests.get", side_effect=requests.Timeout("timed out")),
        pytest.warns(UserWarning, match="Could not fetch menu for mensa-martinsried"),
    ):
        assert not StudentenwerkMenuParser().parse(Canteen.MENSA_MARTINSRIED)


def test_empty_studentenwerk_page_is_reported():
    with (
        patch("menu_parser.requests.get", return_value=response(b"<html><body>No menu</body></html>")),
        pytest.warns(UserWarning, match="No daily menus found"),
    ):
        assert not StudentenwerkMenuParser().parse(Canteen.MENSA_PASING)
