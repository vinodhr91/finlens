from app.metrics import SEC
from app.audit import compute_metrics
from app.providers import base, fmp
from app.providers.synthetic import snapshot


def test_fmp_statement_parsing():
    inc = [{"date": "2025-09-27", "fiscalYear": "2025", "revenue": 400.0, "operatingIncome": 120.0, "netIncome": 100.0,
            "epsDiluted": 6.5}, {"date": "2024-09-28", "fiscalYear": "2024", "revenue": 380.0, "netIncome": 90.0}]
    bal = [{"date": "2025-09-27", "totalAssets": 350.0, "totalCurrentAssets": 150.0, "totalCurrentLiabilities": 140.0,
            "totalDebt": 100.0, "totalStockholdersEquity": 70.0, "cashAndShortTermInvestments": 60.0, "inventory": 7.0}]
    cf = [{"date": "2025-09-27", "operatingCashFlow": 110.0, "capitalExpenditure": -10.0, "depreciationAndAmortization": 11.0}]
    recs = fmp.parse_statements(inc, bal, cf)
    assert [r.fiscal_year for r in recs] == [2025, 2024]
    r = recs[0]
    assert r.capex == 10.0 and r.total_debt == 100.0 and r.eps_diluted == 6.5 and r.operating_cash_flow == 110.0


def test_quote_falls_through_to_next_source(monkeypatch):
    def blocked(*a, **k):
        raise RuntimeError("HTTP 401")
    monkeypatch.setattr(base.market, "fetch_quote", blocked)
    monkeypatch.setattr(base.finnhub, "enabled", lambda: True)
    sentinel = object()
    monkeypatch.setattr(base.finnhub, "fetch_quote", lambda t: sentinel)
    q, name = base.LiveProvider()._quote("AAPL", "live")
    assert q is sentinel and name == "Finnhub"


def test_sources_relabelled_when_fmp_supplies_financials():
    s = snapshot()
    s.sources["financials"] = "Financial Modeling Prep (5 FY, free plan)"
    vals = compute_metrics(s)
    assert all(SEC not in v.source for v in vals.values())
