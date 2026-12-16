# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime

date_pattern = "%d.%m.%Y"
cli_date_format = "dd.mm.yyyy"


def parse_date(date_str: str) -> datetime.date:
    return datetime.datetime.strptime(date_str, date_pattern).date()
