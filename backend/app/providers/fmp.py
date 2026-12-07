"""Financial Modeling Prep (free key, cloud-friendly). Fallback when Yahoo or SEC refuse a cloud host.

Free plan: 250 calls/day, 5 years of annual statements, a limited symbol list.
https://site.financialmodelingprep.com/developer/docs
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Optional

import httpx

from ..config import settings
from ..models import AnnualRecord, Quote

BASE = "https://financialmodelingprep.com/stable"


class FmpError(RuntimeError):
    pass


def enabled() -> bool:
    return bool(settings.fmp_api_key)


def _get(path: str, **params) -> Any:
    if not enabled():
        raise FmpError("FMP_API_KEY is not set")
    r = httpx.get(f"{BASE}/{path}", params={**params, "apikey": settings.fmp_api_key}, timeout=20)
    if r.status_code in (401, 402, 403):
        raise FmpError(f"FMP refused {path} for {params.get('symbol')} (HTTP {r.status_code}; free plan covers a limited symbol list)")
    r.raise_for_status()
    data = r.json()
    if isinstance(data, dict) and data.get("Error Message"):
        raise FmpError(data["Error Message"])
    return data


def _num(d: dict, *keys: str) -> Optional[float]:
    for k in keys:
        v = d.get(k)
        if v is not None:
            return float(v)
    return None


def fetch_quote(ticker: str, lag_days: Optional[int] = None) -> Quote:
    prof = _get("profile", symbol=ticker)
    if not prof:
        raise FmpError(f"No FMP profile for {ticker}")
    p = prof[0]
    price, price_date = _num(p, "price"), date.today().isoformat()
    if lag_days:
        cutoff = date.today() - timedelta(days=lag_days)
        rows = _get("historical-price-eod/light", symbol=ticker,
                    **{"from": (cutoff - timedelta(days=10)).isoformat(), "to": cutoff.isoformat()})
        if not rows:
            raise FmpError(f"No FMP price history around {cutoff} for {ticker}")
        last = max(rows, key=lambda r: r["date"])
        price, price_date = _num(last, "price", "close"), last["date"]
    mcap = _num(p, "marketCap", "mktCap")
    shares = mcap / _num(p, "price") if mcap and _num(p, "price") else None
    return Quote(company_name=p.get("companyName") or ticker, sector=p.get("sector"), industry=p.get("industry"),
                 exchange=p.get("exchange") or p.get("exchangeShortName"), price=price, price_date=price_date,
                 shares_outstanding=shares, eps_ttm=None)


def parse_statements(income: list[dict], balance: list[dict], cash: list[dict]) -> list[AnnualRecord]:
    """Merge the three annual statements by period end date, newest first."""
    by_date: dict[str, dict] = {}
    for rows in (income, balance, cash):
        for row in rows:
            by_date.setdefault(row["date"], {}).update(row)
    out = []
    for d in sorted(by_date, reverse=True):
        r = by_date[d]
        fy = r.get("fiscalYear") or r.get("calendarYear") or d[:4]
        capex = _num(r, "capitalExpenditure", "investmentsInPropertyPlantAndEquipment")
        out.append(AnnualRecord(
            fiscal_year=int(fy), period_end=d,
            revenue=_num(r, "revenue"), operating_income=_num(r, "operatingIncome"),
            net_income=_num(r, "netIncome"), eps_diluted=_num(r, "epsDiluted", "epsdiluted"),
            depreciation_amortization=_num(r, "depreciationAndAmortization"),
            operating_cash_flow=_num(r, "operatingCashFlow", "netCashProvidedByOperatingActivities"),
            capex=abs(capex) if capex is not None else None,
            total_assets=_num(r, "totalAssets"), current_assets=_num(r, "totalCurrentAssets"),
            current_liabilities=_num(r, "totalCurrentLiabilities"), total_debt=_num(r, "totalDebt"),
            total_equity=_num(r, "totalStockholdersEquity"),
            cash_and_short_term_investments=_num(r, "cashAndShortTermInvestments"),
            inventory=_num(r, "inventory"),
        ))
    return out


def fetch_annual_records(ticker: str) -> list[AnnualRecord]:
    args = {"symbol": ticker, "period": "annual", "limit": 5}
    return parse_statements(_get("income-statement", **args), _get("balance-sheet-statement", **args),
                            _get("cash-flow-statement", **args))
