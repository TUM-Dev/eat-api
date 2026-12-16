import json
import typing
from os import PathLike

from lxml import html  # nosec: https://github.com/TUM-Dev/eat-api/issues/19

from eat_api.utils import json_util


def load_html(path: str | PathLike[str]) -> html.Element:
    with open(path, encoding="utf-8") as f:
        return html.fromstring(f.read())


def load_json(path: str | PathLike[str]) -> typing.Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_ordered_json(path: str | PathLike[str]) -> typing.Any:
    return json_util.order_json_objects(load_json(path))


def load_txt(path: str | PathLike[str]) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path: str | PathLike[str], text: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
