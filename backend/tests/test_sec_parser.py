from app.providers.sec_edgar import parse_annual_records, shares_outstanding
from tests.fixtures.synthetic import company_facts, revenue


def test_parses_eleven_years_newest_first():
    recs = parse_annual_records(company_facts())
    assert [r.fiscal_year for r in recs] == list(range(2025, 2014, -1))


def test_ignores_quarterly_and_superseded_entries():
    recs = {r.fiscal_year: r for r in parse_annual_records(company_facts())}
    assert recs[2025].revenue == revenue(2025)  # not the 3-month 10-K value
    assert recs[2024].revenue == revenue(2024)  # not the superseded 999


def test_debt_and_cash_are_summed():
    r = parse_annual_records(company_facts())[0]
    assert r.total_debt == 50 and r.cash_and_short_term_investments == 50


def test_shares_outstanding():
    assert shares_outstanding(company_facts()) == 10.0
