from ragqa.query import expand, for_company


def test_expand_adds_filing_terms():
    assert "cash and cash equivalents" in expand("Which had a bigger cash reserve?")
    assert "headcount" in expand("How many staff does Wipro have?")
    assert "net income" in expand("What was HCLTech's bottom line?")
    assert "revenue" in expand("What were Wipro's sales in FY24?")
    # Terms the filings use themselves are left alone.
    for q in (
        "What was HCLTech's profit?",
        "How many employees did Wipro report?",
        "What was the liquidity risk table total?",
        "What was the loan balance?",
    ):
        assert expand(q) == q
    assert expand("What was the EBIT margin in Q3 FY14?") == "What was the EBIT margin in Q3 FY14?"


def test_for_company_drops_other_names():
    q = "Which company had a bigger cash reserve, Wipro or HCL tech?"
    assert for_company(q, "Wipro") == "Which company had a bigger cash reserve, Wipro?"
    assert for_company(q, "HCLTech") == "Which company had a bigger cash reserve, or HCL tech?"
    assert for_company("Wipro vs HCLTech headcount", "Wipro") == "Wipro vs headcount"
