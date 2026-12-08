"""The companies the corpus covers: names, how questions refer to them, fiscal calendars.

Read from src/ragqa/companies.json, or from the file named by the COMPANIES_FILE
environment variable, so adding a company to the corpus needs no code change:

    {"companies": [
        {"name": "Infosys", "aliases": ["infosys", "infy"], "fiscal_year_start_month": 4}
    ]}

`aliases` are plain phrases matched as whole words, case-insensitively; a space also
matches no space ("hcl tech" matches "HCLTech"). `earlier_calendars` records a fiscal
year that used to start in another month, until the month given by `before`.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

DEFAULT_FILE = Path(__file__).with_name("companies.json")


@dataclass(frozen=True)
class Company:
    name: str
    aliases: tuple[str, ...]
    fiscal_year_start_month: int = 4
    # ((year, month) the calendar changed, fiscal-year start month before that)
    earlier_calendars: tuple[tuple[tuple[int, int], int], ...] = field(default=())

    def patterns(self) -> list[str]:
        return [
            r"\b" + r"\s*".join(re.escape(w) for w in alias.lower().split()) + r"\b"
            for alias in self.aliases
        ]

    def fiscal_year_start(self, year: int, month: int) -> int:
        """The month this company's fiscal year started in, at a given date."""
        for (y, m), start in sorted(self.earlier_calendars):
            if (year, month) < (y, m):
                return start
        return self.fiscal_year_start_month


def _parse(data: dict) -> dict[str, Company]:
    out = {}
    for c in data["companies"]:
        earlier = tuple(
            (tuple(int(x) for x in e["before"].split("-")), int(e["fiscal_year_start_month"]))
            for e in c.get("earlier_calendars", [])
        )
        out[c["name"]] = Company(
            name=c["name"],
            aliases=tuple(c.get("aliases") or [c["name"]]),
            fiscal_year_start_month=int(c.get("fiscal_year_start_month", 4)),
            earlier_calendars=earlier,  # type: ignore[arg-type]
        )
    return out


@lru_cache(maxsize=4)
def _load(path: str) -> dict[str, Company]:
    return _parse(json.loads(Path(path).read_text()))


def companies() -> dict[str, Company]:
    return _load(os.environ.get("COMPANIES_FILE") or str(DEFAULT_FILE))


def company_names() -> str:
    """ "Wipro and HCLTech", "A, B and C"."""
    names = list(companies())
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
