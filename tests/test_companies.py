import json

from ragqa.companies import companies, company_names
from ragqa.filters import fy_quarter_for, parse_filters
from ragqa.generate import build_messages
from ragqa.query import for_company


def test_default_companies():
    assert list(companies()) == ["Wipro", "HCLTech"]
    assert company_names() == "Wipro and HCLTech"
    assert fy_quarter_for(9, 2013, "HCLTech") == ("FY14", "Q1")  # earlier July-June year
    assert fy_quarter_for(9, 2013, "Wipro") == ("FY14", "Q2")


def test_alias_spacing():
    for q in ("HCLTech revenue", "HCL Tech revenue", "hcl technologies revenue", "HCL revenue"):
        assert parse_filters(q).companies == {"HCLTech"}


def test_custom_companies_file(tmp_path, monkeypatch):
    path = tmp_path / "companies.json"
    path.write_text(
        json.dumps(
            {
                "companies": [
                    {"name": "Infosys", "aliases": ["infosys", "infy"]},
                    {"name": "Acme", "aliases": ["acme corp"], "fiscal_year_start_month": 1},
                ]
            }
        )
    )
    monkeypatch.setenv("COMPANIES_FILE", str(path))
    assert company_names() == "Infosys and Acme"
    assert parse_filters("Infy vs Acme Corp revenue").companies == {"Infosys", "Acme"}
    assert parse_filters("Wipro revenue").companies == set()
    assert fy_quarter_for(9, 2026, "Acme") == ("FY26", "Q3")  # calendar-year company
    assert for_company("Infosys or Acme Corp cash?", "Infosys") == "Infosys or cash?"
    assert "questions about Infosys and Acme" in build_messages("q", [])[0].content
