import pytest

from ragqa.filters import QueryFilters, fy_quarter_for, latest_fiscal_years, parse_filters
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
    assert fy_quarter_for(month, year, "Wipro") == expected


@pytest.mark.parametrize(
    ("month", "year", "expected"),
    [
        (9, 2013, ("FY14", "Q1")),  # July-June years
        (3, 2014, ("FY14", "Q3")),
        (6, 2014, ("FY14", "Q4")),
        (6, 2002, ("FY02", "Q4")),
        (9, 2015, ("FY16", "Q1")),  # nine-month transition year Jul 2015 - Mar 2016
        (3, 2016, ("FY16", "Q3")),
        (6, 2016, ("FY17", "Q1")),  # April-March from FY17
        (3, 2017, ("FY17", "Q4")),
        (9, 2026, ("FY27", "Q2")),
    ],
)
def test_hcltech_fiscal_calendar(month, year, expected):
    assert fy_quarter_for(month, year, "HCLTech") == expected


@pytest.mark.parametrize(
    ("query", "companies", "years", "quarters"),
    [
        ("HCLTech revenue in Q3 FY25", {"HCLTech"}, {"FY25"}, {"Q3"}),
        ("HCL Technologies attrition FY2024", {"HCLTech"}, {"FY24"}, set()),
        ("Compare Wipro and HCL headcount in 2025-26", {"Wipro", "HCLTech"}, {"FY26"}, set()),
        ("Wipro dividend in fiscal 2021", {"Wipro"}, {"FY21"}, set()),
        ("second quarter operating margin", set(), set(), {"Q2"}),
        ("What is the gender pay parity ratio?", set(), set(), set()),
    ],
)
def test_parse_filters(query, companies, years, quarters):
    f = parse_filters(query)
    assert set(f.companies) == companies
    assert set(f.fiscal_years) == years
    assert set(f.quarters) == quarters
    assert not f.periods


@pytest.mark.parametrize(
    ("query", "companies", "periods"),
    [
        (
            "Wipro large deal bookings in the September 2026 quarter",
            {"Wipro"},
            {("Wipro", "FY27", "Q2")},
        ),
        (
            "results for the quarter ended June 30, 2026",
            set(),
            {("Wipro", "FY27", "Q1"), ("HCLTech", "FY27", "Q1")},
        ),
        (
            "HCLTech revenue for the quarter ended March 31, 2015",
            {"HCLTech"},
            {("HCLTech", "FY15", "Q3")},
        ),
        (
            "revenue for the quarter ended March 31, 2015",
            set(),
            {("Wipro", "FY15", "Q4"), ("HCLTech", "FY15", "Q3")},
        ),
        ("Wipro results announced on September 2026", {"Wipro"}, {("Wipro", "FY27", "")}),
    ],
)
def test_parse_calendar_dates(query, companies, periods):
    f = parse_filters(query)
    assert set(f.companies) == companies
    assert set(f.periods) == periods
    assert not f.fiscal_years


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


def test_mask_periods_are_per_company():
    def c(company, fy, q):
        return Chunk(
            "x", "x", "t", "d", "", 1, "1", "text", company=company, fiscal_year=fy, quarter=q
        )

    chunks = [
        c("Wipro", "FY15", "Q4"),
        c("Wipro", "FY15", "Q3"),
        c("HCLTech", "FY15", "Q3"),
        c("HCLTech", "FY15", "Q4"),
        c("Wipro", "FY15", ""),
    ]
    f = parse_filters("revenue for the quarter ended March 31, 2015")
    # Wipro's Q4 also searches its FY15 annual documents (the last chunk); HCLTech's Q3 not.
    assert f.mask(chunks).tolist() == [True, False, True, False, True]
    f = parse_filters("Wipro annual results March 2015")
    assert f.mask(chunks).tolist() == [True, True, False, False, True]


@pytest.mark.parametrize(
    ("query", "latest"),
    [
        ("Which company had a bigger cash reserve, Wipro or HCL Tech?", True),
        ("What is Wipro's latest headcount?", True),
        ("How many employees does HCLTech have now?", True),
        ("Compare Wipro and HCL headcount in 2025-26", False),  # period named
        ("What were Wipro's current assets?", False),  # accounting term, not recency
        ("When was Azim Premji first appointed to Wipro's board?", False),
    ],
)
def test_recency_default(query, latest):
    assert parse_filters(query).latest is latest


def test_latest_fiscal_years_and_mask():
    def c(company, fy):
        return Chunk("x", "x", "t", "d", "", 1, "1", "text", company=company, fiscal_year=fy)

    chunks = [
        c("Wipro", "FY99"),
        c("Wipro", "FY26"),
        c("Wipro", "FY27"),
        c("HCLTech", "FY25"),
        c("HCLTech", "FY24"),
        c("HCLTech", "FY03"),
        c("Wipro", ""),
    ]
    latest = latest_fiscal_years(chunks)
    assert latest == {"Wipro": {"FY26", "FY27"}, "HCLTech": {"FY24", "FY25"}}
    f = parse_filters("Who has more cash, Wipro or HCLTech?")
    assert f.mask(chunks, latest).tolist() == [False, True, True, True, True, False, False]
