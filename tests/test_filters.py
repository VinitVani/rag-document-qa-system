import pytest

from ragqa.filters import QueryFilters, fy_quarter_for, parse_filters
from ragqa.ingest import Chunk


@pytest.mark.parametrize(
    ("month", "year", "expected"),
    [
        (9, 2026, ("FY27", "Q2")),
        (4, 2026, ("FY27", "Q1")),
        (12, 2025, ("FY26", "Q3")),
        (3, 2026, ("FY26", "Q4")),
        (1, 2000, ("FY00", "Q4")),
    ],
)
def test_indian_fiscal_calendar(month, year, expected):
    assert fy_quarter_for(month, year) == expected


@pytest.mark.parametrize(
    ("query", "companies", "years", "quarters"),
    [
        ("Wipro large deal bookings in the September 2026 quarter", {"Wipro"}, {"FY27"}, {"Q2"}),
        ("results for the quarter ended June 30, 2026", set(), {"FY27"}, {"Q1"}),
        ("HCLTech revenue in Q3 FY25", {"HCLTech"}, {"FY25"}, {"Q3"}),
        ("HCL Technologies attrition FY2024", {"HCLTech"}, {"FY24"}, set()),
        ("Compare Wipro and HCL headcount in 2025-26", {"Wipro", "HCLTech"}, {"FY26"}, set()),
        ("Wipro dividend in fiscal 2021", {"Wipro"}, {"FY21"}, set()),
        ("second quarter operating margin", set(), set(), {"Q2"}),
        ("What is the gender pay parity ratio?", set(), set(), set()),
        ("Wipro results announced on September 2026", {"Wipro"}, {"FY27"}, set()),
    ],
)
def test_parse_filters(query, companies, years, quarters):
    f = parse_filters(query)
    assert set(f.companies) == companies
    assert set(f.fiscal_years) == years
    assert set(f.quarters) == quarters


def test_mask():
    def c(company, fy, q):
        return Chunk(
            "x", "x", "t", "d", "", 1, "1", "text", company=company, fiscal_year=fy, quarter=q
        )

    chunks = [
        c("Wipro", "FY27", "Q2"),
        c("Wipro", "FY27", "Q1"),
        c("HCLTech", "FY27", "Q2"),
        c("Wipro", "FY27", ""),
    ]
    f = QueryFilters(frozenset({"Wipro"}), frozenset({"FY27"}), frozenset({"Q2"}))
    assert f.mask(chunks).tolist() == [True, False, False, False]
    f = QueryFilters(frozenset({"Wipro"}), frozenset({"FY27"}), frozenset())
    assert f.mask(chunks).tolist() == [True, True, False, True]
    assert QueryFilters().is_empty()
