# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
import subprocess  # noqa: S404 all inputs are fixed
import tempfile
from abc import ABC, abstractmethod
from typing import ClassVar, Dict, Optional, Set

import requests

from eat_api.entities import Canteen, Label, Menu

DEFAULT_TIMEOUT = 10.0


class ParsingError(Exception):
    pass


def pdf_to_text(pdf_bytes: bytes, *, first_page_only: bool = False) -> str:
    if not pdf_bytes.startswith(b"%PDF-"):
        raise ParsingError("Expected PDF content")
    with tempfile.NamedTemporaryFile() as temp_pdf, tempfile.NamedTemporaryFile() as temp_txt:
        temp_pdf.write(pdf_bytes)
        temp_pdf.flush()
        cmd = ["/usr/bin/pdftotext"]
        if first_page_only:
            cmd.extend(["-l", "1"])
        cmd.extend(["-layout", temp_pdf.name, temp_txt.name])
        result = subprocess.run(cmd, check=False)  # noqa: S603 fixed executable and temp paths
        if result.returncode != 0:
            raise ParsingError(f"pdftotext failed with exit code {result.returncode}")
        with open(temp_txt.name, encoding="utf-8") as myfile:
            return myfile.read()


class MenuParser(ABC):
    """Abstract menu parser base class with automatic canteen registration."""

    _registry: ClassVar[Dict[Canteen, type[MenuParser]]] = {}
    canteens: ClassVar[Set[Canteen]] = set()
    _label_subclasses: ClassVar[Dict[str, Set[Label]]] = {}
    # ISO weekday numbers (1 = Monday .. 7 = Sunday)
    weekday_positions: ClassVar[Dict[str, int]] = {
        "mon": 1,
        "tue": 2,
        "wed": 3,
        "thu": 4,
        "fri": 5,
        "sat": 6,
        "sun": 7,
    }

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        for canteen in cls.canteens:
            MenuParser._registry[canteen] = cls

    @classmethod
    def for_canteen(cls, canteen: Canteen) -> Optional[MenuParser]:
        parser_cls = cls._registry.get(canteen)
        return parser_cls() if parser_cls is not None else None

    @staticmethod
    def get_date(year: int, week_number: int, day: int) -> datetime.date:
        return datetime.date.fromisocalendar(year, week_number, day)

    @abstractmethod
    def parse(self, canteen: Canteen) -> Optional[Dict[datetime.date, Menu]]:
        pass

    @classmethod
    def _parse_label(cls, labels_str: str) -> Set[Label]:
        labels: Set[Label] = set()
        for value in labels_str.strip().split(","):
            stripped = value.strip()
            if stripped:
                labels |= cls._label_subclasses.get(stripped, set())
        Label.add_supertype_labels(labels)
        return labels


def fetch_url(url: str, timeout: float = DEFAULT_TIMEOUT) -> requests.Response:
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    return response
